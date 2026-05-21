from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    InvoiceStatus,
    SubscriptionStatus,
)
from apps.billing.services import create_checkout_session


MAX_RETRIES = 3

GRACE_PERIOD_DAYS = 7


@transaction.atomic
def mark_invoice_failed(
    *,
    invoice,
    reason=None,
):

    if invoice.status == InvoiceStatus.PAID:
        return

    invoice.status = InvoiceStatus.FAILED

    invoice.failure_reason = reason or ""

    invoice.grace_period_ends_at = (
        timezone.now() + timedelta(days=GRACE_PERIOD_DAYS)
    )

    invoice.save(
        update_fields=[
            "status",
            "failure_reason",
            "grace_period_ends_at",
        ]
    )

    # subscription enters past_due
    subscription = getattr(
        invoice.merchant,
        "subscription",
        None,
    )

    if subscription:
        subscription.status = SubscriptionStatus.PAST_DUE

        subscription.save(update_fields=["status"])


@transaction.atomic
def retry_invoice_payment(invoice):

    if invoice.retry_count >= MAX_RETRIES:
        return None

    session = create_checkout_session(
        merchant=invoice.merchant,
        amount=invoice.amount,
        currency=invoice.currency,
        email=invoice.merchant.email,
    )

    invoice.retry_count += 1
    invoice.last_retry_at = timezone.now()

    invoice.save(
        update_fields=[
            "retry_count",
            "last_retry_at",
        ]
    )

    return session

@transaction.atomic
def suspend_merchant_for_nonpayment(merchant):

    merchant.is_active = False

    merchant.save(update_fields=["is_active"])

    subscription = getattr(
        merchant,
        "subscription",
        None,
    )

    if subscription:
        subscription.status = SubscriptionStatus.SUSPENDED

        subscription.save(update_fields=["status"])

@transaction.atomic
def reactivate_merchant(merchant):

    merchant.is_active = True

    merchant.save(update_fields=["is_active"])

    subscription = getattr(
        merchant,
        "subscription",
        None,
    )

    if subscription:
        subscription.status = SubscriptionStatus.ACTIVE

        subscription.save(update_fields=["status"])