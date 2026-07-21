import logging
from uuid import uuid4

from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    Invoice,
    InvoiceStatus,
    InvoiceType,
)

logger = logging.getLogger(__name__)


# ==========================================================
# HELPERS
# ==========================================================

def generate_invoice_number():
    """
    Generates a unique invoice number.

    Example:
        INV-3F7A91C2
    """

    return f"INV-{uuid4().hex[:8].upper()}"


# ==========================================================
# CREATE
# ==========================================================

@transaction.atomic
def create_invoice(
    *,
    merchant,
    subscription,
    amount,
    currency,
    invoice_type=InvoiceType.SUBSCRIPTION,
    description="",
    due_at=None,
):
    """
    Creates a new invoice.
    """

    if due_at is None:
        due_at = timezone.now()

    invoice = Invoice.objects.create(
        merchant=merchant,
        subscription=subscription,
        invoice_number=generate_invoice_number(),
        invoice_type=invoice_type,
        description=description,
        amount=amount,
        currency=currency,
        period_start=subscription.current_period_start,
        period_end=subscription.current_period_end,
        due_at=due_at,
        status=InvoiceStatus.OPEN,
    )

    logger.info(
        "billing.invoice.created",
        extra={
            "invoice_id": str(invoice.id),
            "merchant_id": str(merchant.id),
        },
    )

    return invoice


# ==========================================================
# MARK PAID
# ==========================================================

@transaction.atomic
def mark_invoice_paid(invoice):
    """
    Marks an invoice as paid.

    Safe to call multiple times.
    """

    if invoice.status == InvoiceStatus.PAID:
        return invoice

    invoice.status = InvoiceStatus.PAID
    invoice.paid_at = timezone.now()

    invoice.save(
        update_fields=[
            "status",
            "paid_at",
        ]
    )

    logger.info(
        "billing.invoice.paid",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice


# ==========================================================
# MARK FAILED
# ==========================================================

@transaction.atomic
def mark_invoice_failed(
    invoice,
    *,
    reason="",
):
    """
    Marks an invoice as failed.

    This usually indicates that every payment
    attempt has failed.
    """

    if invoice.status == InvoiceStatus.FAILED:
        return invoice

    invoice.status = InvoiceStatus.FAILED

    if reason:
        invoice.metadata["failure_reason"] = reason

    invoice.save(
        update_fields=[
            "status",
            "metadata",
        ]
    )

    logger.warning(
        "billing.invoice.failed",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice


# ==========================================================
# VOID
# ==========================================================

@transaction.atomic
def void_invoice(invoice):
    """
    Voids an invoice.

    Paid invoices cannot be voided.
    """

    if invoice.status == InvoiceStatus.PAID:
        raise ValueError(
            "Paid invoices cannot be voided."
        )

    if invoice.status == InvoiceStatus.VOID:
        return invoice

    invoice.status = InvoiceStatus.VOID

    invoice.save(
        update_fields=[
            "status",
        ]
    )

    logger.info(
        "billing.invoice.voided",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice


# ==========================================================
# REOPEN
# ==========================================================

@transaction.atomic
def reopen_invoice(invoice):
    """
    Reopens a failed invoice.
    """

    if invoice.status == InvoiceStatus.OPEN:
        return invoice

    if invoice.status == InvoiceStatus.PAID:
        raise ValueError(
            "Paid invoices cannot be reopened."
        )

    invoice.status = InvoiceStatus.OPEN

    invoice.save(
        update_fields=[
            "status",
        ]
    )

    logger.info(
        "billing.invoice.reopened",
        extra={
            "invoice_id": str(invoice.id),
        },
    )

    return invoice
