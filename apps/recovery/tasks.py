from celery import shared_task

from django.db import transaction
from django.utils import timezone

from apps.recovery.models import (
    Recovery,
    RecoveryStatus,
)

from apps.recovery.links.services import (
    generate_recovery_link,
)

from apps.messaging.tasks import (
    send_recovery_message,
)

from shared.events.publisher import (
    publish_event,
)


@shared_task(
    bind=True,
    max_retries=3,
)
def execute_recovery_attempt(
    self,
    recovery_id,
):
    """
    Executes a scheduled recovery attempt.

    IMPORTANT:
    Channel/template decisions are already made
    by the Policy Engine + Bandit layer during
    scheduling.

    This task only executes the decision.
    """

    from apps.recovery.services import (
        schedule_next_attempt,
    )

    try:

        with transaction.atomic():

            recovery = (
                Recovery.objects
                .select_for_update()
                .select_related("merchant")
                .get(id=recovery_id)
            )

            # ---------------------------------
            # STOP CONDITIONS
            # ---------------------------------

            if recovery.status != RecoveryStatus.ACTIVE:
                return

            if recovery.attempt_count >= recovery.max_attempts:

                recovery.status = RecoveryStatus.FAILED
                recovery.next_attempt_at = None

                recovery.save(
                    update_fields=[
                        "status",
                        "next_attempt_at",
                    ]
                )

                return

            # ---------------------------------
            # DECISION VALIDATION
            # ---------------------------------

            if not recovery.last_channel:

                recovery.status = RecoveryStatus.FAILED
                recovery.next_attempt_at = None

                recovery.save(
                    update_fields=[
                        "status",
                        "next_attempt_at",
                    ]
                )

                return

            if not recovery.last_template:

                recovery.status = RecoveryStatus.FAILED
                recovery.next_attempt_at = None

                recovery.save(
                    update_fields=[
                        "status",
                        "next_attempt_at",
                    ]
                )

                return

            # ---------------------------------
            # GENERATE RECOVERY LINK
            # ---------------------------------

            recovery_link = generate_recovery_link(
                recovery_id=recovery.id,
                merchant_id=recovery.merchant_id,
                channel=recovery.last_channel,
            )

            # ---------------------------------
            # UPDATE ATTEMPT STATE
            # ---------------------------------

            recovery.attempt_count += 1
            recovery.last_attempt_at = timezone.now()

            recovery.save(
                update_fields=[
                    "attempt_count",
                    "last_attempt_at",
                ]
            )

            attempt_number = recovery.attempt_count
            channel = recovery.last_channel
            template = recovery.last_template

            order_id = recovery.order_id
            amount = str(recovery.amount)
            merchant_id = recovery.merchant_id

    except Recovery.DoesNotExist:
        return

    # ---------------------------------
    # SEND MESSAGE
    # ---------------------------------

    try:

        send_recovery_message.delay(
            recovery_id=str(recovery_id),
            channel=channel,
            template=template,
            context={
                "order_id": order_id,
                "amount": amount,
                "recovery_link": recovery_link,
            },
        )

    except Exception as exc:

        raise self.retry(
            exc=exc,
            countdown=60,
        )

    # ---------------------------------
    # ANALYTICS EVENT
    # ---------------------------------

    publish_event(
        "recovery.attempted.v1",
        {
            "merchant_id": str(merchant_id),
            "recovery_id": str(recovery_id),
            "channel": channel,
            "template": template,
            "attempt": attempt_number,
        },
    )

    # ---------------------------------
    # SCHEDULE NEXT ATTEMPT
    # ---------------------------------

    recovery.refresh_from_db()

    if recovery.status == RecoveryStatus.ACTIVE:
        schedule_next_attempt(recovery)