from django.utils import timezone

from apps.billing.models import (
    BillingRecord,
    BillingStatus,
)


# ==========================================
# GET MERCHANT INVOICES
# ==========================================
def get_merchant_invoices(
    merchant,
):
    """
    Returns merchant invoices newest first
    """

    return (
        BillingRecord.objects
        .filter(
            merchant=merchant,
        )
        .order_by("-created_at")
    )


# ==========================================
# GET OPEN INVOICES
# ==========================================
def get_open_invoices(
    merchant,
):
    """
    Pending or failed invoices
    """

    return (
        BillingRecord.objects
        .filter(
            merchant=merchant,
            status__in=[
                BillingStatus.PENDING,
                BillingStatus.FAILED,
            ],
        )
        .order_by("-created_at")
    )


# ==========================================
# GET OVERDUE INVOICES
# ==========================================
def get_overdue_invoices():
    """
    System-wide overdue invoices
    """

    now = timezone.now()

    return (
        BillingRecord.objects
        .filter(
            status=BillingStatus.FAILED,
            expires_at__lt=now,
        )
    )


# ==========================================
# GET UNPAID TOTAL
# ==========================================
def get_unpaid_total(
    merchant,
):
    """
    Total unpaid invoice amount
    """

    invoices = (
        BillingRecord.objects
        .filter(
            merchant=merchant,
            status__in=[
                BillingStatus.PENDING,
                BillingStatus.FAILED,
            ],
        )
    )

    total = sum(
        invoice.amount
        for invoice in invoices
    )

    return total


# ==========================================
# GET INVOICE BY REFERENCE
# ==========================================
def get_invoice_by_reference(
    reference,
):
    """
    Fetch invoice safely
    """

    return (
        BillingRecord.objects
        .filter(
            provider_reference=reference,
        )
        .first()
    )