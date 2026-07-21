from django.db.models import QuerySet

from apps.billing.models import (
    Invoice,
    InvoiceStatus,
)


# ==========================================================
# BASE QUERYSET
# ==========================================================

INVOICE_QS = (
    Invoice.objects
    .select_related(
        "merchant",
        "subscription",
        "subscription__plan",
    )
)


# ==========================================================
# SINGLE INVOICE
# ==========================================================

def get_invoice(
    invoice_id,
) -> Invoice | None:
    """
    Returns an invoice by ID.
    """

    return INVOICE_QS.filter(
        id=invoice_id,
    ).first()

def get_invoice_for_merchant(
    invoice_id,
    merchant,
) -> Invoice | None:
    """
    Returns an invoice only if it belongs to the merchant.
    """

    return INVOICE_QS.filter(
        id=invoice_id,
        merchant=merchant,
    ).first()

def get_invoice_by_number(
    invoice_number,
) -> Invoice | None:
    """
    Returns an invoice by invoice number.
    """

    return INVOICE_QS.filter(
        invoice_number=invoice_number,
    ).first()


def get_latest_invoice(
    merchant,
) -> Invoice | None:
    """
    Returns the merchant's most recent invoice.
    """

    return (
        INVOICE_QS.filter(
            merchant=merchant,
        )
        .order_by("-created_at")
        .first()
    )


def get_open_invoice(
    merchant,
) -> Invoice | None:
    """
    Returns the merchant's oldest open invoice.
    """

    return (
        INVOICE_QS.filter(
            merchant=merchant,
            status=InvoiceStatus.OPEN,
        )
        .order_by("due_at")
        .first()
    )


# ==========================================================
# COLLECTIONS
# ==========================================================

def get_merchant_invoices(
    merchant,
) -> QuerySet[Invoice]:
    """
    Returns every invoice belonging to a merchant.
    """

    return (
        INVOICE_QS.filter(
            merchant=merchant,
        )
        .order_by("-created_at")
    )


def get_outstanding_invoices(
    merchant,
) -> QuerySet[Invoice]:
    """
    Returns invoices that still require payment.
    """

    return (
        INVOICE_QS.filter(
            merchant=merchant,
            status__in=[
                InvoiceStatus.OPEN,
                InvoiceStatus.FAILED,
            ],
        )
        .order_by("due_at")
    )


def get_paid_invoices(
    merchant,
) -> QuerySet[Invoice]:
    """
    Returns paid invoices.
    """

    return (
        INVOICE_QS.filter(
            merchant=merchant,
            status=InvoiceStatus.PAID,
        )
        .order_by("-paid_at")
    )


def get_failed_invoices() -> QuerySet[Invoice]:
    """
    Returns all failed invoices.
    Useful for dunning jobs.
    """

    return INVOICE_QS.filter(
        status=InvoiceStatus.FAILED,
    )

def get_due_invoices() -> QuerySet[Invoice]:
    """
    Returns invoices that are due for collection.
    Useful for scheduled billing jobs.
    """

    return (
        INVOICE_QS.filter(
            status=InvoiceStatus.OPEN,
        )
        .order_by("due_at")
    )