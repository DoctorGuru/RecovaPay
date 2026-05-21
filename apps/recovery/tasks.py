from django.utils import timezone
from celery import shared_task
from django.db import transaction

from apps.recovery.models import Recovery, RecoveryStatus
from apps.recovery.strategies.failed_payment import build_strategy

from apps.recovery.links.services import generate_recovery_link
from apps.messaging.tasks import send_recovery_message

from shared.events.publisher import publish_event


@shared_task(bind=True, max_retries=3)
def execute_recovery_attempt(self, recovery_id):
    from apps.recovery.services import schedule_next_attempt
    try:
        # ------------------------
        # LOCK ROW (CRITICAL)
        # ------------------------
        with transaction.atomic():
            recovery = (
                Recovery.objects
                .select_for_update()
                .get(id=recovery_id)
            )

            # ------------------------
            # STOP CONDITIONS
            # ------------------------
            if recovery.status != RecoveryStatus.ACTIVE:
                return

            if recovery.attempt_count >= recovery.max_attempts:
                recovery.status = RecoveryStatus.FAILED
                recovery.save(update_fields=["status"])
                return

            # ------------------------
            # STRATEGY
            # ------------------------
            strategy = build_strategy(recovery)

            if not strategy.get("should_retry", True):
                recovery.status = RecoveryStatus.FAILED
                recovery.save(update_fields=["status"])
                return

            # ------------------------
            # GENERATE LINK
            # ------------------------
            link = generate_recovery_link(
                recovery_id=recovery.id,
                merchant_id=recovery.merchant_id,
                channel=strategy["channel"],
            )

            # ------------------------
            # INCREMENT ATTEMPT (INSIDE LOCK)
            # ------------------------
            recovery.attempt_count += 1
            recovery.last_attempt_at = timezone.now()
            recovery.save(
                update_fields=["attempt_count", "last_attempt_at"]
            )

            attempt_number = recovery.attempt_count

    except Recovery.DoesNotExist:
        return

    # ------------------------
    # SEND MESSAGE (ASYNC)
    # ------------------------
    send_recovery_message.delay(
        recovery_id=recovery.id,
        channel=strategy["channel"],
        template=strategy["template"],
        context={
            "order_id": recovery.order_id,
            "amount": str(recovery.amount),
            "recovery_link": link,
        },
    )

    # ------------------------
    # EMIT EVENT (AFTER SAFE EXECUTION)
    # ------------------------
    publish_event({
        "event_type": "recovery.attempted.v1",
        "payload": {
            "merchant_id": recovery.merchant_id,
            "recovery_id": recovery.id,
            "channel": strategy["channel"],
            "attempt": attempt_number,
            "template": strategy["template"],
        }
    })

    # ------------------------
    # SCHEDULE NEXT ATTEMPT
    # ------------------------
    schedule_next_attempt(recovery)