from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from apps.billing.models import (
    BillingRecord,
    BillingStatus,
)


# ==========================================
# BILLING SUMMARY
# ==========================================
def merchant_billing_summary(
    merchant,
    billed=False,
):
    """
    Merchant billing analytics summary
    """

    qs = BillingRecord.objects.filter(
        merchant=merchant,
        billed=billed,
    )

    recovered = (
        qs.aggregate(
            total=Sum("recovered_amount")
        )["total"]
        or Decimal("0")
    )

    billed_total = (
        qs.aggregate(
            total=Sum("billed_amount")
        )["total"]
        or Decimal("0")
    )

    return {
        "entries": qs.count(),
        "total_recovered": float(recovered),
        "total_billed": float(billed_total),
    }


# ==========================================
# RETRYABLE BILLING RECORD
# ==========================================
def get_retryable_billing_record(
    reference: str,
):
    """
    Returns retryable billing record safely
    """

    try:
        record = BillingRecord.objects.get(
            provider_reference=reference
        )

    except BillingRecord.DoesNotExist:
        return None

    # Already paid
    if record.status == BillingStatus.PAID:
        return None

    # Already expired
    if record.status == BillingStatus.EXPIRED:
        return None

    # Hard expiration
    if (
        record.expires_at
        and record.expires_at < timezone.now()
    ):
        return None

    return record


# ==========================================
# BILLING ACCESS CONTROL
# ==========================================
def merchant_has_billing_access(
    merchant,
):
    """
    Determines if merchant can use platform
    """

    if not merchant.is_active:
        return False

    subscription = getattr(
        merchant,
        "subscription",
        None,
    )

    # No subscription system yet
    if not subscription:
        return True

    allowed_statuses = [
        "active",
        "past_due",
    ]

    return (
        subscription.status
        in allowed_statuses
    )


# ==========================================
# OVERDUE BILLING RECORDS
# ==========================================
def get_overdue_billing_records():
    """
    Billing records awaiting payment retry
    """

    return BillingRecord.objects.filter(
        status=BillingStatus.FAILED,
    )


# ==========================================
# FAILED BILLING TOTAL
# ==========================================
def get_failed_billing_total(
    merchant,
):
    """
    Total failed invoice value
    """

    total = (
        BillingRecord.objects
        .filter(
            merchant=merchant,
            status=BillingStatus.FAILED,
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0")
    )

    return float(total)