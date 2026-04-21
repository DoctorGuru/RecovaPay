from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.db import transaction

from apps.merchants.models import Merchant
from apps.orders.models import AbandonedCheckout
from shared.utils import normalize_email, normalize_phone
from decimal import Decimal


def track_checkout_event(payload: dict, shop: str):
    """
    Production-grade Shopify checkout ingestion.

    Guarantees:
    - Idempotent updates
    - No destructive overwrites
    - State-aware updates
    - Global-safe normalization (phone/email)
    """

    merchant = Merchant.objects.filter(
        shop_domain=shop,
        is_active=True
    ).first()

    if not merchant:
        return None

    # -------------------------------------------------
    # 🔥 CANONICAL ID (STRICT)
    # -------------------------------------------------
    checkout_id = str(payload.get("token") or payload.get("id"))
    if not checkout_id:
        return None

    # -------------------------------------------------
    # 🔥 PARSE TIMES SAFELY
    # -------------------------------------------------
    created_at = _safe_parse_datetime(payload.get("created_at"))
    updated_at = _safe_parse_datetime(payload.get("updated_at"))

    # -------------------------------------------------
    # 🔥 NORMALIZED FIELDS (GLOBAL SAFE)
    # -------------------------------------------------
    email = normalize_email(payload.get("email"))
    phone = normalize_phone(payload.get("phone"))

    with transaction.atomic():

        checkout = (
            AbandonedCheckout.objects
            .select_for_update()
            .filter(shopify_checkout_id=checkout_id)
            .first()
        )

        # -------------------------------------------------
        # CREATE (FIRST SEEN)
        # -------------------------------------------------
        if not checkout:
            checkout = AbandonedCheckout.objects.create(
                merchant=merchant,
                shopify_checkout_id=checkout_id,
                customer_email=email,
                customer_phone=phone,
                checkout_url=payload.get("abandoned_checkout_url"),
                created_at=created_at or timezone.now(),
                updated_at=updated_at,
                is_recovered=False,
                total_amount=_safe_decimal(payload.get("total_price")),
            )
            return checkout

        # -------------------------------------------------
        # 🔥 STALE UPDATE PROTECTION
        # -------------------------------------------------
        if checkout.updated_at and updated_at:
            if updated_at <= checkout.updated_at:
                return checkout  # ignore stale webhook

        # -------------------------------------------------
        # 🔥 STATE DETECTION
        # -------------------------------------------------
        if payload.get("completed_at"):
            checkout.is_recovered = True

        # -------------------------------------------------
        # 🔥 NON-DESTRUCTIVE UPDATES
        # -------------------------------------------------
        fields_to_update = []

        if email and email != checkout.customer_email:
            checkout.customer_email = email
            fields_to_update.append("customer_email")

        if phone and phone != checkout.customer_phone:
            checkout.customer_phone = phone
            fields_to_update.append("customer_phone")

        if payload.get("abandoned_checkout_url"):
            checkout.checkout_url = payload.get("abandoned_checkout_url")
            fields_to_update.append("checkout_url")

        if updated_at:
            checkout.updated_at = updated_at
            fields_to_update.append("updated_at")

        if payload.get("completed_at"):
            fields_to_update.append("is_recovered")

        if fields_to_update:
            checkout.save(update_fields=fields_to_update)

    return checkout


# ---------------------------------------------------
# HELPERS
# ---------------------------------------------------

def _safe_parse_datetime(value):
    if not value:
        return None
    try:
        return parse_datetime(value)
        
    except Exception:
        return None
    

def _safe_decimal(value):
    try:
        return Decimal(str(value)) if value is not None else Decimal("0")
    except Exception:
        return Decimal("0")