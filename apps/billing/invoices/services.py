import logging
import uuid

from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    BillingRecord,
    BillingStatus,
)

from apps.billing.providers import (
    get_provider,
)

logger = logging.getLogger(__name__)


# ==========================================
# CREATE INVOICE
# ==========================================
@transaction.atomic
def create_invoice(
    *,
    merchant,
    amount,
    currency,
    email,
    provider_name="paystack",
    metadata=None,
):
    """
    Creates hosted billing invoice
    """

    provider = get_provider(
        provider_name
    )

    reference = str(uuid.uuid4())

    result = provider.create_payment_link(
        amount=amount,
        currency=currency,
        email=email,
        reference=reference,
    )

    invoice = BillingRecord.objects.create(
        merchant=merchant,
        amount=amount,
        currency=currency,
        email=email,
        provider=provider_name,
        provider_reference=reference,
        payment_link=result["payment_link"],
        status=BillingStatus.PENDING,
        metadata=metadata or {},
    )

    logger.info(
        "Invoice created",
        extra={
            "merchant_id": str(merchant.id),
            "invoice_id": str(invoice.id),
            "reference": reference,
        },
    )

    return invoice


# ==========================================
# MARK INVOICE PAID
# ==========================================
@transaction.atomic
def mark_invoice_paid(
    invoice,
):
    """
    Marks invoice paid safely
    """

    if invoice.status == BillingStatus.PAID:
        return invoice

    invoice.status = BillingStatus.PAID

    invoice.paid_at = timezone.now()

    invoice.save(
        update_fields=[
            "status",
            "paid_at",
        ]
    )

    logger.info(
        "Invoice paid",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice


# ==========================================
# EXPIRE INVOICE
# ==========================================
@transaction.atomic
def expire_invoice(
    invoice,
):
    """
    Expires invoice safely
    """

    if invoice.status == BillingStatus.PAID:
        return invoice

    invoice.status = BillingStatus.EXPIRED

    invoice.save(
        update_fields=[
            "status",
        ]
    )

    logger.info(
        "Invoice expired",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice


# ==========================================
# FAIL INVOICE
# ==========================================
@transaction.atomic
def fail_invoice(
    *,
    invoice,
    reason=None,
):
    """
    Marks invoice failed
    """

    if invoice.status == BillingStatus.PAID:
        return invoice

    invoice.status = BillingStatus.FAILED

    invoice.failure_reason = reason or ""

    invoice.save(
        update_fields=[
            "status",
            "failure_reason",
        ]
    )

    logger.warning(
        "Invoice failed",
        extra={
            "invoice_id": str(invoice.id),
            "reason": reason,
        },
    )

    return invoice