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