import logging

from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    PaymentAttempt,
    PaymentStatus,
)

logger = logging.getLogger(__name__)


# ==========================================================
# CREATE
# ==========================================================

@transaction.atomic
def create_payment_attempt(
    *,
    invoice,
    provider,
    provider_reference,
    payment_url="",
):
    """
    Creates a new payment attempt for an invoice.
    """

    payment = PaymentAttempt.objects.create(
        invoice=invoice,
        provider=provider,
        provider_reference=provider_reference,
        payment_url=payment_url,
        amount=invoice.amount,
        currency=invoice.currency,
    )

    logger.info(
        "billing.payment.created",
        extra={
            "payment_id": str(payment.id),
            "invoice_id": str(invoice.id),
        },
    )

    return payment


# ==========================================================
# SUCCESS
# ==========================================================

@transaction.atomic
def mark_payment_success(
    payment,
    *,
    provider_transaction_id="",
    provider_payload=None,
):
    """
    Marks a payment attempt as successful.

    Safe to call multiple times.
    """

    if payment.status == PaymentStatus.SUCCESS:
        return payment

    payment.status = PaymentStatus.SUCCESS
    payment.completed_at = timezone.now()
    payment.verified_at = timezone.now()

    if provider_transaction_id:
        payment.provider_transaction_id = provider_transaction_id

    if provider_payload is not None:
        payment.provider_payload = provider_payload

    payment.save(
        update_fields=[
            "status",
            "completed_at",
            "verified_at",
            "provider_transaction_id",
            "provider_payload",
        ]
    )

    logger.info(
        "billing.payment.success",
        extra={
            "payment_id": str(payment.id),
        },
    )

    return payment


# ==========================================================
# FAILURE
# ==========================================================

@transaction.atomic
def mark_payment_failed(
    payment,
    *,
    reason="",
    provider_payload=None,
):
    """
    Marks a payment attempt as failed.

    Safe to call multiple times.
    """

    if payment.status == PaymentStatus.FAILED:
        return payment

    payment.status = PaymentStatus.FAILED
    payment.completed_at = timezone.now()
    payment.verified_at = timezone.now()

    if reason:
        payment.failure_reason = reason

    if provider_payload is not None:
        payment.provider_payload = provider_payload

    payment.save(
        update_fields=[
            "status",
            "failure_reason",
            "completed_at",
            "verified_at",
            "provider_payload",
        ]
    )

    logger.warning(
        "billing.payment.failed",
        extra={
            "payment_id": str(payment.id),
        },
    )

    return payment


# ==========================================================
# RETRY
# ==========================================================

@transaction.atomic
def create_retry_attempt(
    *,
    previous_payment,
    provider_reference,
    payment_url="",
):
    """
    Creates a new payment attempt for a retry.
    """

    return create_payment_attempt(
        invoice=previous_payment.invoice,
        provider=previous_payment.provider,
        provider_reference=provider_reference,
        payment_url=payment_url,
    )

