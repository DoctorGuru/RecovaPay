from django.db import transaction
from django.utils import timezone

import pytz

from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)
from apps.messaging.providers import PROVIDERS
from apps.messaging.template_engine.renderer import (
    render_message,
)


def send_message(
    *,
    merchant_id,
    recovery,
    channel,
    template,
    context,
):
    """
    Core messaging dispatcher.

    Guarantees:
    - idempotent per attempt
    - template-driven rendering
    - provider isolation
    - observability
    - timezone-aware analytics
    """

    provider = PROVIDERS.get(channel)

    if not provider:
        raise ValueError(
            f"No provider for channel: {channel}"
        )

    # ------------------------
    # CONTACT VALIDATION
    # ------------------------
    target = (
        recovery.email
        if channel == "email"
        else recovery.phone
    )

    if not target:
        raise ValueError(
            f"No contact available for channel={channel}"
        )

    # ------------------------
    # ATTEMPT NUMBER
    # ------------------------
    attempt_number = recovery.attempt_count

    # ------------------------
    # IDEMPOTENCY
    # ------------------------
    existing = (
        MessageLog.objects
        .filter(
            recovery_id=recovery.id,
            channel=channel,
            template=template,
            attempt_number=attempt_number,
        )
        .only("id", "status")
        .first()
    )

    if (
        existing
        and existing.status == MessageStatus.SENT
    ):
        return existing

    # ------------------------
    # TEMPLATE RENDERING
    # ------------------------
    content, template_used = render_message(
        category="failed_payment",
        channel=channel,
        reason=context.get(
            "failure_reason",
            "generic",
        ),
        context=context,
    )

    # ------------------------
    # CREATE LOG
    # ------------------------
    with transaction.atomic():
        log = MessageLog.objects.create(
            merchant_id=merchant_id,
            recovery_id=recovery.id,

            attempt_number=attempt_number,

            channel=channel,

            to_email=(
                recovery.email
                if channel == "email"
                else None
            ),

            to_phone=(
                recovery.phone
                if channel == "whatsapp"
                else None
            ),

            template=template_used,
            rendered_content=content,

            status=MessageStatus.PENDING,
        )

    # ------------------------
    # SEND MESSAGE
    # ------------------------
    try:

        result = provider.send(
            to=target,
            content=content,
            metadata={
                "recovery_id": str(recovery.id),
                "channel": channel,
            },
        )

        if result.get("success"):

            now = timezone.now()

            merchant_timezone = getattr(
                recovery.merchant,
                "timezone",
                "UTC",
            )

            try:
                tz = pytz.timezone(
                    merchant_timezone
                )
            except Exception:
                tz = pytz.UTC

            local_time = now.astimezone(tz)

            log.status = MessageStatus.SENT
            log.sent_at = now

            log.local_send_hour = (
                local_time.hour
            )

            log.local_send_weekday = (
                local_time.weekday()
            )

            log.provider_message_id = (
                result.get(
                    "provider_message_id"
                )
            )

        else:
            log.status = MessageStatus.FAILED
            log.error = result.get(
                "error",
                "Provider returned failure",
            )

    except Exception as exc:

        log.status = MessageStatus.FAILED
        log.error = str(exc)

    # ------------------------
    # SAVE FINAL STATE
    # ------------------------
    log.save(
        update_fields=[
            "status",
            "sent_at",
            "provider",
            "provider_message_id",
            "error",
            "local_send_hour",
            "local_send_weekday",
        ]
    )

    return log