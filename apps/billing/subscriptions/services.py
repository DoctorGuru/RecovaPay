from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.billing.models import Invoice


@transaction.atomic
def generate_subscription_invoice(subscription):
    """
    Creates recurring monthly invoice
    """

    plan = subscription.plan

    invoice = Invoice.objects.create(
        merchant=subscription.merchant,
        amount=plan.monthly_price,
        currency=plan.currency,
        billing_type="subscription",
        period_start=subscription.current_period_start,
        period_end=subscription.current_period_end,
        due_at=timezone.now(),
        metadata={
            "plan": plan.name,
        },
    )

    return invoice