import re
from typing import Optional

import phonenumbers


# ---------------------------------------------------
# CUSTOMER IDENTIFIER
# ---------------------------------------------------

def extract_customer_identifier(checkout, default_region: str = "US") -> Optional[str]:
    """
    Returns the best contact identifier for messaging.

    Priority:
    1. Phone (E.164 normalized)
    2. Email
    """

    phone = normalize_phone(checkout.customer_phone, default_region)
    if phone:
        return phone

    email = normalize_email(checkout.customer_email)
    if email:
        return email

    return None


# ---------------------------------------------------
# EMAIL
# ---------------------------------------------------

def normalize_email(email: Optional[str]) -> Optional[str]:
    if not email:
        return None

    email = email.strip().lower()

    if "@" not in email or "." not in email:
        return None

    return email


# ---------------------------------------------------
# PHONE (GLOBAL E.164)
# ---------------------------------------------------

def normalize_phone(phone: Optional[str], default_region: str = "US") -> Optional[str]:
    if not phone:
        return None

    phone = re.sub(r"[^\d+]", "", phone)

    try:
        parsed = phonenumbers.parse(phone, default_region)

        if not phonenumbers.is_valid_number(parsed):
            return None

        return f"+{parsed.country_code}{parsed.national_number}"

    except phonenumbers.NumberParseException:
        return None


# ---------------------------------------------------
# TYPE DETECTION (OPTIONAL BUT USEFUL)
# ---------------------------------------------------

def get_identifier_type(identifier: str) -> str:
    if identifier.isdigit():
        return "phone"
    return "email"



def get_canonical_entity_id(entity):
    """
    Global canonical identity resolver.

    Priority:
    1. Shopify IDs (external, stable across systems)
    2. Fallback to internal DB ID
    """

    if hasattr(entity, "shopify_checkout_id") and entity.shopify_checkout_id:
        return str(entity.shopify_checkout_id)

    if hasattr(entity, "shopify_order_id") and entity.shopify_order_id:
        return str(entity.shopify_order_id)

    return str(entity.id)


def normalize_entity_id(entity_type, entity_id):
    """
    Normalize raw entity_id → canonical ID.

    Handles BOTH:
    - internal DB IDs (int)
    - canonical Shopify IDs (string)
    """

    from apps.orders.models import AbandonedCheckout, Order

    # -------------------------------------------------
    # 🔥 If already canonical → return immediately
    # -------------------------------------------------
    if isinstance(entity_id, str) and not entity_id.isdigit():
        return entity_id

    # -------------------------------------------------
    # 🔥 Otherwise treat as DB ID
    # -------------------------------------------------
    if entity_type == "abandoned_cart":
        checkout = AbandonedCheckout.objects.filter(
            id=entity_id
        ).only("shopify_checkout_id").first()

        if checkout and checkout.shopify_checkout_id:
            return str(checkout.shopify_checkout_id)

    if entity_type == "failed_payment":
        order = Order.objects.filter(
            id=entity_id
        ).only("shopify_order_id").first()

        if order and order.shopify_order_id:
            return str(order.shopify_order_id)

    return str(entity_id)