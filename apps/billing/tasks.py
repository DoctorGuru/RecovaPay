import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.billing.models import (
    MerchantSubscription,
    SubscriptionStatus,
    UsageBillingConfig,
)

from apps.billing.subscriptions.services import (
    generate_subscription_invoice,
)

from apps.billing.usage.services import (
    generate_usage_invoice,
)

logger = logging.getLogger(__name__)


# ==========================================
# GENERATE BILLING INVOICES
# ==========================================
@shared_task(
    bind=True,
    max_retries=3,
)
def generate_billing_invoices(self):
    """
    Periodic billing invoice generation.

    Handles:
    - recurring subscription billing
    - usage-based billing

    Production-safe:
    - isolates failures per merchant
    - prevents whole-task crashes
    - avoids duplicate retries
    """

    now = timezone.now()

    # ==========================================
    # SUBSCRIPTION BILLING
    # ==========================================
    subscriptions = (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.ACTIVE,
            next_billing_at__lte=now,
        )
    )

    failed_subscriptions = []

    for subscription in subscriptions:

        try:

            with transaction.atomic():

                invoice = generate_subscription_invoice(
                    subscription
                )

                logger.info(
                    "Subscription invoice generated",
                    extra={
                        "merchant_id": str(
                            subscription.merchant_id
                        ),
                        "subscription_id": str(
                            subscription.id
                        ),
                        "invoice_id": str(invoice.id),
                    },
                )

        except Exception:

            logger.exception(
                "Failed generating subscription invoice",
                extra={
                    "merchant_id": str(
                        subscription.merchant_id
                    ),
                    "subscription_id": str(
                        subscription.id
                    ),
                },
            )

            failed_subscriptions.append(
                str(subscription.id)
            )

            continue

    # ==========================================
    # USAGE BILLING
    # ==========================================
    configs = (
        UsageBillingConfig.objects
        .select_related("merchant")
        .filter(
            is_active=True,
            merchant__is_active=True,
        )
    )

    failed_usage_configs = []

    for config in configs:

        try:

            with transaction.atomic():

                invoice = generate_usage_invoice(
                    merchant=config.merchant,
                    config=config,
                )

                logger.info(
                    "Usage invoice generated",
                    extra={
                        "merchant_id": str(
                            config.merchant_id
                        ),
                        "config_id": str(
                            config.id
                        ),
                        "invoice_id": str(invoice.id),
                    },
                )

        except Exception:

            logger.exception(
                "Failed generating usage invoice",
                extra={
                    "merchant_id": str(
                        config.merchant_id
                    ),
                    "config_id": str(
                        config.id
                    ),
                },
            )

            failed_usage_configs.append(
                str(config.id)
            )

            continue

    # ==========================================
    # FINAL SUMMARY
    # ==========================================
    logger.info(
        "Billing cycle completed",
        extra={
            "subscription_failures": len(
                failed_subscriptions
            ),
            "usage_failures": len(
                failed_usage_configs
            ),
        },
    )