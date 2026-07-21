import logging

from django.db import transaction
from django.utils import timezone

from apps.analytics.models import RecoveryOutcome
from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)
from apps.recovery.models import Recovery


logger = logging.getLogger(__name__)


@transaction.atomic
def record_recovery_success(*, recovery: Recovery, amount):
    """
    Records successful recovery and attributes it
    to the last successfully delivered message.
    """

    now = timezone.now()

    # ------------------------
    # FIND ATTRIBUTED MESSAGE
    # ------------------------
    message = (
        MessageLog.objects
        .filter(
            recovery_id=recovery.id,
            status=MessageStatus.SENT,
        )
        .only(
            "id",
            "channel",
            "template",
            "sent_at",
        )
        .order_by("-sent_at")
        .first()
    )

    if not message:
        logger.warning(
            "outcome.no_message_found",
            extra={
                "recovery_id": str(recovery.id),
            },
        )
        return None

    # ------------------------
    # IDEMPOTENCY
    # ------------------------
    existing = (
        RecoveryOutcome.objects
        .filter(recovery_id=recovery.id)
        .only("id")
        .first()
    )

    if existing:
        return existing

    # ------------------------
    # RECOVERY LATENCY
    # ------------------------
    latency_minutes = None

    if message.sent_at:
        latency = now - message.sent_at

        latency_minutes = max(
            0,
            int(latency.total_seconds() / 60),
        )

    # ------------------------
    # CREATE OUTCOME
    # ------------------------
    outcome = RecoveryOutcome.objects.create(
        merchant_id=recovery.merchant_id,
        recovery=recovery,

        message_id=message.id,

        channel=message.channel,
        template=message.template,

        amount=amount,

        recovery_latency_minutes=latency_minutes,

        created_at=now,
    )

    logger.info(
        "outcome.recorded",
        extra={
            "recovery_id": str(recovery.id),
            "message_id": str(message.id),
            "channel": message.channel,
            "template": message.template,
            "latency_minutes": latency_minutes,
        },
    )

    return outcome