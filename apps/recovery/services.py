import logging

from django.db import transaction
from django.utils import timezone

from apps.analytics.services_outcomes import (
record_recovery_success,
)

from apps.recovery.intelligence.decision_service import (
build_recovery_decision,
)

from apps.recovery.models import (
Recovery,
RecoveryStatus,
)

from apps.recovery.tasks import (
execute_recovery_attempt,
)

from shared.events.publisher import (
publish_event,
)

logger = logging.getLogger(__name__)

@transaction.atomic
def create_recovery(**kwargs):
    """
    Create a recovery record and start recovery flow.
    """
    recovery = Recovery.objects.create(**kwargs)
    transaction.on_commit(
        lambda: publish_event(
            "recovery.created.v1",
            {
                "merchant_id": str(recovery.merchant_id),
                "recovery_id": str(recovery.id),
                "failure_reason": recovery.failure_reason,
            },
        )
    )

    transaction.on_commit(
        lambda: schedule_next_attempt(recovery)
    )

    logger.info(
        "recovery.created",
        extra={
            "recovery_id": str(recovery.id),
            "merchant_id": str(recovery.merchant_id),
        },
    )

    return recovery

def _mark_failed(recovery: Recovery, reason: str,):
    """
    Put recovery into terminal FAILED state.
    """

    recovery.status = RecoveryStatus.FAILED
    recovery.next_attempt_at = None

    recovery.save(
        update_fields=[
            "status",
            "next_attempt_at",
        ]
    )

    logger.info(
        reason,
        extra={
            "recovery_id": str(recovery.id),
        },
    )

def schedule_next_attempt(recovery: Recovery,):
        """
        Determine next recovery action and
        schedule execution.
        """
        recovery.refresh_from_db()

        if recovery.status == RecoveryStatus.RECOVERED:
            return

        if recovery.status == RecoveryStatus.FAILED:
            return

        if recovery.attempt_count >= recovery.max_attempts:

            _mark_failed(
                recovery,
                "recovery.max_attempts_reached",
            )

            return

        decision = build_recovery_decision(
            recovery
        )

        if not decision.should_retry:

            _mark_failed(
                recovery,
                "recovery.no_retry_decision",
            )

            return

        if decision.delay is None:

            _mark_failed(
                recovery,
                "recovery.missing_delay",
            )

            return

        next_attempt_at = (
            timezone.now()
            + decision.delay
        )

        recovery.next_attempt_at = next_attempt_at
        recovery.last_channel = decision.channel
        recovery.last_template = decision.template
        recovery.status = RecoveryStatus.ACTIVE

        recovery.save(
            update_fields=[
                "next_attempt_at",
                "last_channel",
                "last_template",
                "status",
            ]
        )

        execute_recovery_attempt.apply_async(
            args=[str(recovery.id)],
            eta=next_attempt_at,
        )

        logger.info(
            "recovery.attempt_scheduled",
            extra={
                "recovery_id": str(recovery.id),
                "channel": decision.channel,
                "template": decision.template,
                "next_attempt_at": str(
                    next_attempt_at
                ),
            },
        )


@transaction.atomic
def mark_recovered(*, recovery, amount,):
    """
    Mark recovery as successful.
    """

    if recovery.status == RecoveryStatus.RECOVERED:

        logger.info(
            "recovery.already_recovered",
            extra={
                "recovery_id": str(
                    recovery.id
                ),
            },
        )

        return recovery

    recovery.status = (
        RecoveryStatus.RECOVERED
    )
    recovery.recovered_at = (
        timezone.now()
    )
    recovery.amount_recovered = amount

    # terminal state
    recovery.next_attempt_at = None

    recovery.save(
        update_fields=[
            "status",
            "recovered_at",
            "amount_recovered",
            "next_attempt_at",
        ]
    )

    record_recovery_success(
        recovery=recovery,
        amount=amount,
    )

    transaction.on_commit(
        lambda: publish_event(
            "recovery.succeeded.v1",
            {
                "merchant_id": str(
                    recovery.merchant_id
                ),
                "recovery_id": str(
                    recovery.id
                ),
                "amount": str(amount),
            },
        )
    )

    logger.info(
        "recovery.succeeded",
        extra={
            "recovery_id": str(
                recovery.id
            ),
            "merchant_id": str(
                recovery.merchant_id
            ),
            "amount": str(amount),
        },
    )

    return recovery
