from decimal import Decimal, InvalidOperation
from typing import Dict

from apps.ingestion.types import (
    PaymentFailureEvent,
    PaymentSuccessEvent,
)


# ------------------------
# SAFE HELPERS
# ------------------------

def _safe_decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        return Decimal("0.00")


def _normalize_reason(raw: str) -> str:
    raw = (raw or "").lower()

    if "insufficient" in raw:
        return "insufficient_funds"

    if "expired" in raw:
        return "expired_card"

    if "declined" in raw:
        return "card_declined"

    if "incorrect" in raw:
        return "incorrect_details"

    return "unknown"


def _extract_order_reference(data: Dict) -> str:
    """
    Shopify may send:
    - order_id
    - checkout_id
    - id
    """

    return (
        str(data.get("order_id"))
        or str(data.get("checkout_id"))
        or str(data.get("id"))
    )


def _extract_contact(data: Dict):
    customer = data.get("customer") or {}

    email = (
        customer.get("email")
        or data.get("email")
    )

    phone = (
        customer.get("phone")
        or data.get("phone")
    )

    return email, phone


# ------------------------
# FAILED PAYMENT
# ------------------------

def is_failed_payment(data: Dict) -> bool:
    """
    Robust Shopify failed-payment detection
    """

    status = (data.get("financial_status") or "").lower()

    return status in {
        "failed",
        "voided",
    }


def extract_payment_failure(data: Dict) -> PaymentFailureEvent:
    email, phone = _extract_contact(data)

    raw_reason = (
        data.get("gateway_failure_reason")
        or data.get("financial_status")
        or ""
    )

    return PaymentFailureEvent(
        external_id=str(data.get("id")),
        order_id=_extract_order_reference(data),

        amount=_safe_decimal(
            data.get("total_price")
            or data.get("amount")
        ),

        currency=data.get("currency") or "USD",

        email=email,
        phone=phone,

        failure_reason=_normalize_reason(raw_reason),
        raw_failure_reason=raw_reason,

        source_type="ingestion",
        source_name="shopify",

        raw_payload=data,
    )


# ------------------------
# SUCCESS PAYMENT
# ------------------------

def is_successful_payment(data: Dict) -> bool:
    """
    Detect successful Shopify payment
    """

    status = (
        data.get("financial_status")
        or data.get("status")
        or ""
    ).lower()

    return status in {
        "paid",
        "success",
        "succeeded",
    }


def extract_payment_success(data: Dict) -> PaymentSuccessEvent:
    email, phone = _extract_contact(data)

    return PaymentSuccessEvent(
        external_id=str(data.get("id")),
        order_id=_extract_order_reference(data),

        amount=_safe_decimal(
            data.get("total_price")
            or data.get("amount")
        ),

        currency=data.get("currency") or "USD",

        email=email,
        phone=phone,

        source_type="ingestion",
        source_name="shopify",

        raw_payload=data,
    )