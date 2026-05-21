from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from apps.analytics.models import (
    RecoveryOutcome,
)

from apps.billing.models import (
    UsageBillingConfig,
)


# ==========================================
# GET ACTIVE USAGE CONFIGS
# ==========================================
def get_active_usage_configs():
    """
    Active usage billing configs
    """

    return (
        UsageBillingConfig.objects
        .select_related("merchant")
        .filter(
            is_active=True,
        )
    )


# ==========================================
# GET BILLING PERIOD START
# ==========================================
def get_usage_period_start(
    *,
    config,
):
    """
    Calculates usage billing window
    """

    return (
        timezone.now()
        - timezone.timedelta(
            days=config.billing_cycle_days
        )
    )


# ==========================================
# GET RECOVERED AMOUNT
# ==========================================
def get_recovered_amount(
    *,
    merchant,
    since,
):
    """
    Total recovered revenue
    for billing period
    """

    total = (
        RecoveryOutcome.objects
        .filter(
            merchant=merchant,
            created_at__gte=since,
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
    )

    return total or Decimal("0")


# ==========================================
# CALCULATE USAGE INVOICE AMOUNT
# ==========================================
def calculate_usage_invoice_amount(
    *,
    recovered_amount,
    config,
):
    """
    Calculates merchant invoice
    """

    invoice_amount = (
        recovered_amount
        * config.percentage_fee
    ) / Decimal("100")

    if (
        invoice_amount
        < config.minimum_invoice_amount
    ):
        invoice_amount = (
            config.minimum_invoice_amount
        )

    return invoice_amount