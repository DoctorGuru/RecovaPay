import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.recovery.links.models import RecoveryLink


logger = logging.getLogger(__name__)


DEFAULT_LINK_EXPIRY_HOURS = 72


def generate_recovery_link(
    *,
    recovery_id,
    merchant_id,
    channel,
    expires_in_hours=DEFAULT_LINK_EXPIRY_HOURS,
):
    """
    Generates secure recovery link.

    Guarantees:
    - cryptographically secure
    - expirable
    - analytics-ready
    - attribution-capable
    """

    token = secrets.token_urlsafe(32)

    expires_at = timezone.now() + timedelta(
        hours=expires_in_hours
    )

    link = RecoveryLink.objects.create(
        recovery_id=recovery_id,
        merchant_id=merchant_id,
        channel=channel,
        token=token,
        expires_at=expires_at,
    )

    logger.info(
        "recovery.link.generated",
        extra={
            "link_id": str(link.id),
            "merchant_id": str(merchant_id),
            "recovery_id": str(recovery_id),
            "channel": channel,
        },
    )

    base_url = getattr(
        settings,
        "RECOVERY_BASE_URL",
        "http://localhost:8000",
    ).rstrip("/")

    return f"{base_url}/r/{token}"