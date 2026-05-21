from django.utils import timezone
from django.db import transaction

from apps.messaging.models import MessageLog, MessageStatus
from apps.messaging.providers import PROVIDERS
from apps.messaging.template_engine.renderer import render_message


def send_message(*, merchant_id, recovery, channel, template, context):
    """
    Core messaging dispatcher

    Guarantees:
    - idempotent per attempt
    - template-driven rendering
    - safe provider execution
    - full observability
    """

    provider = PROVIDERS.get(channel)

    if not provider:
        raise ValueError(f"No provider for channel: {channel}")

    # ------------------------
    # 1. CONTACT VALIDATION
    # ------------------------
    target = (
        recovery.email if channel == "email"
        else recovery.phone
    )

    if not target:
        raise ValueError(f"No contact available for channel={channel}")

    # ------------------------
    # 2. IDEMPOTENCY CHECK (CRITICAL)
    # ------------------------
    existing = MessageLog.objects.filter(
        recovery_id=recovery.id,
        channel=channel,
        template=template,
    ).only("id", "status").first()

    if existing and existing.status == MessageStatus.SENT:
        return existing  # already sent successfully

    # ------------------------
    # 3. TEMPLATE RENDERING
    # ------------------------
    content, template_used = render_message(
        category="failed_payment",
        channel=channel,
        reason=context.get("failure_reason", "generic"),
        context=context,
    )

    # ------------------------
    # 4. CREATE LOG (ATOMIC)
    # ------------------------
    with transaction.atomic():
        log = MessageLog.objects.create(
            merchant_id=merchant_id,
            recovery_id=recovery.id,
            channel=channel,
            to_email=recovery.email if channel == "email" else None,
            to_phone=recovery.phone if channel == "whatsapp" else None,
            template=template_used,
            rendered_content=content,
            status=MessageStatus.PENDING,
        )

    # ------------------------
    # 5. SEND (ISOLATED)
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
            log.status = MessageStatus.SENT
            log.sent_at = timezone.now()
            log.provider_message_id = result.get("provider_message_id")
        else:
            log.status = MessageStatus.FAILED
            log.error = result.get("error")

    except Exception as e:
        # hard failure (network, provider crash, etc.)
        log.status = MessageStatus.FAILED
        log.error = str(e)

    # ------------------------
    # 6. SAVE FINAL STATE
    # ------------------------
    log.save(
        update_fields=[
            "status",
            "sent_at",
            "provider_message_id",
            "error",
        ]
    )

    return log