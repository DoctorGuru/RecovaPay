import logging

from apps.billing.models import (
    BillingProvider,
)

from apps.billing.providers.base import (
    BaseBillingProvider,
)

from apps.billing.providers.exceptions import (
    PaymentVerificationError,
)

from apps.billing.providers.types import (
    ProviderSubscription,
    PaymentVerification,
)

from apps.billing.plans.selectors import (
    get_provider_config,
)

from apps.shopify_integration.services.billing import (
    create_app_subscription,
    get_app_subscription,
    cancel_app_subscription,
)

logger = logging.getLogger(__name__)


class ShopifyBillingProvider(BaseBillingProvider):
    """
    Shopify Billing provider.

    This class adapts Shopify Billing to the generic billing
    provider interface used by the billing domain.

    It contains NO business logic.
    All business rules belong inside apps.billing.
    """

    provider = BillingProvider.SHOPIFY

    # ==========================================================
    # CREATE SUBSCRIPTION
    # ==========================================================

    def create_subscription(
        self,
        *,
        merchant,
        plan,
        return_url,
    ) -> ProviderSubscription:
        """
        Create a Shopify App Subscription.

        Returns a normalized ProviderSubscription.
        """

        provider_config = get_provider_config(
            plan=plan,
            provider=self.provider,
        )

        result = create_app_subscription(
            merchant=merchant,
            plan=plan,
            provider_config=provider_config,
            return_url=return_url,
        )

        subscription = result["subscription"]

        logger.info(
            "billing.shopify.subscription.created",
            extra={
                "merchant_id": str(merchant.id),
                "provider": self.provider,
                "provider_subscription_id": subscription["id"],
            },
        )

        return ProviderSubscription(
            subscription_id=subscription["id"],
            approval_url=result["confirmation_url"],
            status=subscription["status"],
            payload=result,
        )

    # ==========================================================
    # VERIFY SUBSCRIPTION
    # ==========================================================

    def verify_payment(
        self,
        *,
        merchant,
        reference: str,
    ) -> PaymentVerification:
        """
        Verify the Shopify subscription.

        Shopify App Billing is subscription-based,
        so verification means retrieving the latest
        subscription state.
        """

        subscription = get_app_subscription(
            merchant=merchant,
            subscription_id=reference,
        )

        status = subscription["status"]

        success = status == "ACTIVE"

        if not success:
            raise PaymentVerificationError(
                f"Shopify subscription is '{status}'."
            )

        line_items = subscription.get(
            "lineItems",
            [],
        )

        line_item_id = None

        if line_items:
            line_item_id = line_items[0].get("id")

        logger.info(
            "billing.shopify.subscription.verified",
            extra={
                "merchant_id": str(merchant.id),
                "provider_subscription_id": subscription["id"],
            },
        )

        return PaymentVerification(
            success=True,
            transaction_id=subscription["id"],
            reference=reference,
            subscription_id=subscription["id"],
            #
            # Shopify does not expose a real customer id here.
            #
            customer_id="",
            current_period_end=None,
            payload={
                **subscription,
                "line_item_id": line_item_id,
            },
        )

    # ==========================================================
    # CANCEL SUBSCRIPTION
    # ==========================================================

    def cancel_subscription(
        self,
        *,
        subscription,
    ) -> None:
        """
        Cancel a Shopify subscription.
        """

        cancel_app_subscription(
            merchant=subscription.merchant,
            provider_subscription_id=(
                subscription.provider_subscription_id
            ),
        )

        logger.info(
            "billing.shopify.subscription.cancelled",
            extra={
                "subscription_id": str(subscription.id),
                "merchant_id": str(subscription.merchant.id),
            },
        )