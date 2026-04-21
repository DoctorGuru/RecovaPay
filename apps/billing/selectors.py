from django.db.models import Sum
from apps.billing.models import BillingLedger


def merchant_billing_summary(merchant, billed=False):
    qs = BillingLedger.objects.filter(
        merchant=merchant,
        billed=billed,
    )

    return {
        "entries": qs.count(),
        "total_recovered": qs.aggregate(
            total=Sum("recovered_amount")
        )["total"] or 0,
        "total_billed": qs.aggregate(
            total=Sum("billed_amount")
        )["total"] or 0,
    }
