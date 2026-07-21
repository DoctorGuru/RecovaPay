import logging
from dataclasses import dataclass

from django.db import transaction
from apps.billing.models import PaymentStatus, SubscriptionStatus
from apps.billing.invoices.services import (
    mark_invoice_failed,
    mark_invoice_paid,
)

from apps.billing.payments.services import (
   
    mark_payment_failed,
    mark_payment_success,
)

from apps.billing.providers import get_provider
from apps.billing.providers.exceptions import (
    PaymentVerificationError,
)
from apps.billing.subscriptions.services import (
    activate_subscription,
    cancel_subscription,
    suspend_subscription,
)

logger = logging.getLogger(__name__)


# ==========================================================
# SUBSCRIPTION
# ==========================================================

@transaction.atomic
def start_subscription(
    *,
    merchant,
    subscription,
    provider_name,
    return_url,
):
    """
    Starts a subscription with the configured billing provider.

    Unlike checkout-based providers, this method does NOT create
    invoices or payment attempts. Those are created after the
    provider confirms the subscription via callback/webhook.
    """

    provider = get_provider(provider_name)

    try:
        provider_subscription = provider.create_subscription(
            merchant=merchant,
            plan=subscription.plan,
            return_url=return_url,
        )

    except Exception:
        logger.exception(
            "billing.subscription.provider_error",
            extra={
                "merchant_id": str(merchant.id),
                "provider": provider_name,
            },
        )
        raise

    subscription.provider = provider_name
    subscription.provider_subscription_id = (
        provider_subscription.subscription_id
    )

    subscription.save(
        update_fields=[
            "provider",
            "provider_subscription_id",
            "updated_at",
        ],
    )

    logger.info(
        "billing.subscription.started",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": str(subscription.id),
            "provider": provider_name,
        },
    )

    return provider_subscription


# ==========================================================
# SUCCESS
# ==========================================================

@transaction.atomic
def process_successful_payment(
    *,
    payment,
    provider_transaction_id="",
    provider_payload=None,
):
    """
    Completes the billing workflow after a successful payment.
    """

    if payment.status == PaymentStatus.SUCCESS:
        return payment

    mark_payment_success(
        payment,
        provider_transaction_id=provider_transaction_id,
        provider_payload=provider_payload,
    )

    invoice = payment.invoice

    mark_invoice_paid(invoice)

    if invoice.subscription:
        activate_subscription(
            invoice.subscription,
        )

    logger.info(
        "billing.payment.completed",
        extra={
            "payment_id": str(payment.id),
            "invoice_id": str(invoice.id),
        },
    )

    return payment


# ==========================================================
# FAILURE
# ==========================================================

@transaction.atomic
def process_failed_payment(
    *,
    payment,
    reason="",
    provider_payload=None,
):
    """
    Handles a failed payment.
    """

    if payment.status == PaymentStatus.FAILED:
        return payment

    mark_payment_failed(
        payment,
        reason=reason,
        provider_payload=provider_payload,
    )

    invoice = payment.invoice

    mark_invoice_failed(
        invoice,
        reason=reason,
    )

    if invoice.subscription:
        suspend_subscription(
            invoice.subscription,
        )

    logger.warning(
        "billing.payment.failed",
        extra={
            "payment_id": str(payment.id),
            "invoice_id": str(invoice.id),
        },
    )

    return payment


# ==========================================================
# CANCEL
# ==========================================================

@transaction.atomic
def cancel_merchant_subscription(
    subscription,
):
    """
    Cancels a merchant subscription.

    Provider cancellation should already have
    completed successfully.
    """

    cancel_subscription(
        subscription,
    )

    logger.info(
        "billing.subscription.cancelled",
        extra={
            "subscription_id": str(subscription.id),
        },
    )

    return subscription

@transaction.atomic
def activate_provider_subscription(
    *,
    merchant,
    subscription,
):
    """
    Activates a merchant subscription after the billing
    provider confirms the subscription.
    """

    provider = get_provider(
        subscription.provider,
    )

    try:
        verification = provider.verify_payment(
            merchant=merchant,
            reference=subscription.provider_subscription_id,
        )

    except Exception:
        logger.exception(
            "billing.subscription.verification_failed",
            extra={
                "merchant_id": str(merchant.id),
                "provider": subscription.provider,
            },
        )
        raise

    if not verification.success:
        raise PaymentVerificationError(
            "Subscription verification failed."
        )

    activate_subscription(
        subscription=subscription,
        provider_transaction_id=verification.transaction_id,
        provider_payload=verification.payload,
        provider_subscription_id=subscription.provider_subscription_id,
    )
    
    if subscription.status == SubscriptionStatus.ACTIVE:
        merchant.is_billing_active = True

        merchant.save(
            update_fields=[
                "is_billing_active",
                "updated_at",
            ],
        )

    merchant.save(
        update_fields=[
            "is_billing_active",
            "updated_at",
        ],
    )

    logger.info(
        "billing.subscription.activated",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription