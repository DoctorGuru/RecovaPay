import logging
from django.db import transaction
from django.utils import timezone

from apps.merchants.models import Merchant

logger = logging.getLogger(__name__)


# -----------------------------
# Helpers
# -----------------------------
def normalize_shop_domain(domain: str) -> str:
    if not domain:
        return ""

    return (
        domain.strip()
        .lower()
        .replace("https://", "")
        .replace("http://", "")
        .rstrip("/")
    )


def _get_metadata(merchant: Merchant) -> dict:
    return merchant.metadata or {}


# -----------------------------
# Services
# -----------------------------
@transaction.atomic
def upsert_merchant(
    *,
    shop_domain: str,
    name: str | None = None,
    email: str | None = None,
) -> Merchant:
    """
    Idempotent merchant upsert for Shopify.

    - Safe for webhook retries
    - Safe under concurrency
    - Uses metadata for platform-specific fields
    """

    shop_domain = normalize_shop_domain(shop_domain)

    # Lock existing row if present
    merchant = (
        Merchant.objects.select_for_update()
        .filter(metadata__shop_domain=shop_domain)
        .first()
    )

    created = False

    if not merchant:
        merchant = Merchant.objects.create(
            name=name or shop_domain,
            email=email or "",
            is_active=True,
            metadata={
                "shop_domain": shop_domain,
                "platform": "shopify",
                "installed_at": timezone.now().isoformat(),
            },
        )
        created = True

    else:
        metadata = _get_metadata(merchant)
        updated_fields = []

        # Reactivate if previously disabled
        if not merchant.is_active:
            merchant.is_active = True
            updated_fields.append("is_active")

        # Update name if changed
        if name and merchant.name != name:
            merchant.name = name
            updated_fields.append("name")

        # Update email if changed
        if email and merchant.email != email:
            merchant.email = email
            updated_fields.append("email")

        # Ensure metadata consistency
        if metadata.get("shop_domain") != shop_domain:
            metadata["shop_domain"] = shop_domain

        # Always refresh install timestamp (handles reinstall)
        metadata["installed_at"] = timezone.now().isoformat()
        metadata["platform"] = "shopify"

        merchant.metadata = metadata
        updated_fields.append("metadata")

        merchant.save(update_fields=updated_fields)

    logger.info(
        "merchant.upsert",
        extra={
            "merchant_id": str(merchant.id),
            "shop_domain": shop_domain,
            "created": created,
        },
    )

    return merchant


# -----------------------------
@transaction.atomic
def mark_merchant_uninstalled(*, shop_domain: str) -> None:
    """
    Idempotent uninstall handler.

    - Keeps historical data
    - Disables merchant safely
    """

    shop_domain = normalize_shop_domain(shop_domain)

    merchant = (
        Merchant.objects.select_for_update()
        .filter(metadata__shop_domain=shop_domain)
        .first()
    )

    if not merchant:
        logger.warning(
            "merchant.uninstall.unknown",
            extra={"shop_domain": shop_domain},
        )
        return

    metadata = _get_metadata(merchant)

    # Already uninstalled → no-op
    if not merchant.is_active and metadata.get("uninstalled_at"):
        return

    metadata["uninstalled_at"] = timezone.now().isoformat()

    merchant.is_active = False
    merchant.metadata = metadata

    merchant.save(update_fields=["is_active", "metadata"])

    logger.info(
        "merchant.uninstalled",
        extra={
            "merchant_id": str(merchant.id),
            "shop_domain": shop_domain,
        },
    )