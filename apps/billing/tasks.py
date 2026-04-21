from celery import shared_task
from django.utils import timezone
from apps.merchants.models import Merchant
from apps.billing.models import SubscriptionInvoice

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=60,
    retry_kwargs={"max_retries": 5},
)
def bill_merchant_usage_task(self, merchant_id):
    """
    Background job to bill a merchant via Shopify.
    """
    from apps.billing.services import bill_merchant_usage
    try:
        merchant = Merchant.objects.get(
            id=merchant_id,
            is_active=True,
            is_installed=True,
        )
    except Merchant.DoesNotExist:
        return None

    if not merchant.access_token:
        return None

    if not merchant.usage_line_item_id:
        return None

    return bill_merchant_usage(merchant)

@shared_task
def bill_subscriptions():
    now = timezone.now()

    merchants = Merchant.objects.filter(
        subscription_active=True,
        subscription_plan__plan_type="subscription",
    )

    for merchant in merchants:
        plan = merchant.subscription_plan

        exists = SubscriptionInvoice.objects.filter(
            merchant=merchant,
            period_start__month=now.month,
            period_start__year=now.year,
        ).exists()

        if exists:
            continue

        SubscriptionInvoice.objects.create(
            merchant=merchant,
            plan=plan,
            amount=plan.monthly_price,
            period_start=now.replace(day=1),
            period_end=now,
        )