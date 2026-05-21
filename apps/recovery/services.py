from django.utils import timezone
from django.db import transaction

from apps.recovery.models import Recovery, RecoveryStatus
from apps.recovery.strategies.failed_payment import build_strategy
from apps.recovery.tasks import execute_recovery_attempt
from apps.analytics.services_outcomes import record_recovery_success
from shared.events.publisher import publish_event


def create_recovery(**kwargs):
    """
    Create recovery and emit event safely after DB commit
    """
    with transaction.atomic():
        recovery = Recovery.objects.create(**kwargs)

        transaction.on_commit(lambda: publish_event({
            "event_type": "recovery.created.v1",
            "payload": {
                "merchant_id": recovery.merchant_id,
                "recovery_id": recovery.id,
                "failure_reason": recovery.failure_reason,
            }
        }))

        schedule_next_attempt(recovery)

        return recovery


def schedule_next_attempt(recovery: Recovery):
    """
    Determines next recovery attempt and schedules Celery task
    """

    if recovery.attempt_count >= recovery.max_attempts:
        recovery.status = RecoveryStatus.FAILED
        recovery.save(update_fields=["status"])
        return

    strategy = build_strategy(recovery)

    if not strategy.get("should_retry", True):
        recovery.status = RecoveryStatus.FAILED
        recovery.save(update_fields=["status"])
        return

    delay = strategy.get("delay")

    if delay is None:
        recovery.status = RecoveryStatus.FAILED
        recovery.save(update_fields=["status"])
        return

    next_attempt_at = timezone.now() + delay

    recovery.next_attempt_at = next_attempt_at
    recovery.status = RecoveryStatus.ACTIVE
    recovery.save(update_fields=["next_attempt_at", "status"])

    execute_recovery_attempt.apply_async(
        args=[recovery.id],
        eta=next_attempt_at,
    )


def mark_recovered(*, recovery, amount):
    if recovery.status == "recovered":
        return recovery

    recovery.status = "recovered"
    recovery.recovered_at = timezone.now()
    recovery.amount_recovered = amount
    recovery.save(update_fields=["status", "recovered_at", "amount_recovered"])

    # ------------------------
    # RECORD OUTCOME (NEW)
    # ------------------------
    record_recovery_success(
        recovery=recovery,
        amount=amount,
    )

    # ------------------------
    # EMIT EVENT (OPTIONAL)
    # ------------------------
    publish_event({
        "event_type": "recovery.succeeded.v1",
        "payload": {
            "merchant_id": recovery.merchant_id,
            "recovery_id": recovery.id,
            "amount": str(amount),
        }
    })

    return recovery