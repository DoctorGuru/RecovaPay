import json

from apps.recovery.services import create_recovery, mark_recovered
from apps.recovery.models import Recovery


def handle_payment_failed(*, store, data):
    """
    Business logic for failed payment
    """

    external_payment_id = str(data.get("id"))

    # Idempotency
    if Recovery.objects.filter(
        external_payment_id=external_payment_id
    ).exists():
        return

    amount = data.get("total_price") or data.get("amount")
    currency = data.get("currency")

    customer = data.get("customer") or {}

    email = customer.get("email")
    phone = customer.get("phone")

    failure_reason = data.get("financial_status", "unknown")
    order_id = data.get("id")

    create_recovery(
        merchant_id=store.merchant_id,
        order_id=order_id,
        amount=amount,
        currency=currency,
        email=email,
        phone=phone,
        failure_reason=failure_reason,
        external_payment_id=external_payment_id,
        status="pending",
    )


def handle_payment_success(*, store, data):
    """
    Business logic for successful payment
    """

    external_payment_id = str(data.get("id"))
    order_id = data.get("id")

    amount = data.get("total_price") or data.get("amount")

    recovery = None

    if external_payment_id:
        recovery = Recovery.objects.filter(
            external_payment_id=external_payment_id,
            merchant_id=store.merchant_id,
        ).first()

    if not recovery and order_id:
        recovery = Recovery.objects.filter(
            order_id=order_id,
            merchant_id=store.merchant_id,
            status__in=["pending", "active"],
        ).first()

    if not recovery:
        return

    if recovery.status == "recovered":
        return

    mark_recovered(
        recovery=recovery,
        amount=amount,
    )