import logging
from django.utils import timezone
from django.db import transaction

from apps.messaging.models import MessageLog
from apps.recovery.models import Recovery
from apps.analytics.models import RecoveryOutcome

logger = logging.getLogger(__name__)


@transaction.atomic
def record_recovery_success(*, recovery: Recovery, amount):
    """
    Records successful recovery and attributes it to a message.
    """

    # ------------------------
    # FIND LAST MESSAGE (ATTRIBUTION)
    # ------------------------
    message = (
        MessageLog.objects
        .filter(recovery_id=recovery.id)
        .order_by("-created_at")
        .first()
    )

    if not message:
        logger.warning(
            "outcome.no_message_found",
            extra={"recovery_id": recovery.id},
        )
        return None

    # ------------------------
    # IDEMPOTENCY
    # ------------------------
    existing = RecoveryOutcome.objects.filter(
        recovery_id=recovery.id
    ).only("id").first()

    if existing:
        return existing

    # ------------------------
    # CREATE OUTCOME
    # ------------------------
    outcome = RecoveryOutcome.objects.create(
        merchant_id=recovery.merchant_id,
        recovery=recovery,

        channel=message.channel,
        template=message.template,

        amount=amount,

        message_id=message.id,

        created_at=timezone.now(),
    )

    logger.info(
        "outcome.recorded",
        extra={
            "recovery_id": recovery.id,
            "channel": message.channel,
            "template": message.template,
        },
    )

    return outcome