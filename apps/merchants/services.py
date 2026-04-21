import logging
from django.db import transaction, IntegrityError
from django.utils import timezone

from apps.merchants.models import Merchant

logger = logging.getLogger(__name__)


# -----------------------------
# Helpers
# -----------------------------

def normalize_shop_domain(domain: str) -> str:
    return (
        domain.strip()
        .lower()
        .replace("https://", "")
        .replace("http://", "")
    )


# -----------------------------
# Services
# -----------------------------

@transaction.atomic
def upsert_merchant(
    *,
    shop_domain: str,
    owner=None,
    name: str | None = None,
) -> Merchant:
    """
    Creates or updates a Merchant record.

    Handles:
    - First install
    - Re-install
    - Idempotent webhook retries

    Does NOT handle:
    - OAuth token storage
    - Billing activation
    """

    shop_domain = normalize_shop_domain(shop_domain)

    try:
        merchant, created = Merchant.objects.get_or_create(
            shop_domain=shop_domain,
            defaults={
                "name": name or shop_domain,
                "owner": owner,
                "is_installed": True,
                "is_active": True,
                "installed_at": timezone.now(),  # ✅ first install
            },
        )

    except IntegrityError:
        merchant = Merchant.objects.select_for_update().get(
            shop_domain=shop_domain
        )
        created = False

    updated_fields = []

    if not created:
        # Re-install
        if not merchant.is_installed:
            merchant.is_installed = True
            merchant.installed_at = timezone.now()  # ✅ re-install timestamp
            updated_fields.extend(["is_installed", "installed_at"])

        if not merchant.is_active:
            merchant.is_active = True
            updated_fields.append("is_active")

        # Update name if changed
        if name and merchant.name != name:
            merchant.name = name
            updated_fields.append("name")

        # Attach owner if missing
        if owner and merchant.owner_id is None:
            merchant.owner = owner
            updated_fields.append("owner")

        if updated_fields:
            merchant.save(update_fields=updated_fields)

    logger.info(
        "Merchant upserted",
        extra={
            "shop_domain": shop_domain,
            "created": created,
        },
    )

    return merchant


# -----------------------------

@transaction.atomic
def mark_merchant_uninstalled(*, shop_domain: str) -> None:
    """
    Marks a merchant as uninstalled.

    Called from Shopify uninstall webhook.
    Idempotent and safe.
    """

    shop_domain = normalize_shop_domain(shop_domain)

    try:
        merchant = Merchant.objects.select_for_update().get(
            shop_domain=shop_domain
        )
    except Merchant.DoesNotExist:
        logger.warning(
            "Uninstall webhook for unknown merchant",
            extra={"shop_domain": shop_domain},
        )
        return

    updated_fields = []

    if merchant.is_installed:
        merchant.is_installed = False
        merchant.uninstalled_at = timezone.now()  # ✅ uninstall timestamp
        updated_fields.extend(["is_installed", "uninstalled_at"])

    if merchant.is_active:
        merchant.is_active = False
        updated_fields.append("is_active")

    if merchant.subscription_active:
        merchant.subscription_active = False
        updated_fields.append("subscription_active")

    if updated_fields:
        merchant.save(update_fields=updated_fields)

    logger.info(
        "Merchant marked uninstalled",
        extra={"shop_domain": shop_domain},
    )