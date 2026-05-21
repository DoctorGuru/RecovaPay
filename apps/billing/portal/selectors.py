from apps.billing.models import (
    BillingRecord,
    MerchantSubscription
)


def get_billing_records(merchant):

    return (
        BillingRecord.objects
        .filter(merchant=merchant)
        .order_by("-created_at")
    )


def get_subscription(merchant):

    return (
        MerchantSubscription.objects
        .filter(merchant=merchant)
        .select_related("plan")
        .first()
    )


def get_usage_entries(merchant):

    return (
        BillingRecord.objects
        .filter(merchant=merchant)
        .order_by("-created_at")
    )