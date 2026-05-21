from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    Invoice,
)

from apps.billing.usage.selectors import (
    get_usage_period_start,
    get_recovered_amount,
    calculate_usage_invoice_amount,
)


# ==========================================
# GENERATE USAGE INVOICE
# ==========================================
@transaction.atomic
def generate_usage_invoice(
    *,
    merchant,
    config,
):
    """
    Bills merchant based on
    recovered revenue
    """

    # ==========================================
    # BILLING WINDOW
    # ==========================================
    since = get_usage_period_start(
        config=config,
    )

    # ==========================================
    # RECOVERED REVENUE
    # ==========================================
    recovered_amount = (
        get_recovered_amount(
            merchant=merchant,
            since=since,
        )
    )

    # ==========================================
    # INVOICE AMOUNT
    # ==========================================
    invoice_amount = (
        calculate_usage_invoice_amount(
            recovered_amount=recovered_amount,
            config=config,
        )
    )

    # ==========================================
    # CREATE INVOICE
    # ==========================================
    invoice = Invoice.objects.create(
        merchant=merchant,
        amount=invoice_amount,
        currency=merchant.currency,
        billing_type="usage",
        period_start=since,
        period_end=timezone.now(),
        due_at=timezone.now(),
        metadata={
            "recovered_amount": str(
                recovered_amount
            ),
            "percentage_fee": str(
                config.percentage_fee
            ),
        },
    )

    return invoice