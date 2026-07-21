import logging

from config.settings import base as settings
from django.shortcuts import redirect
from django.views import View

from apps.billing.providers.exceptions import (
    BillingProviderError,
)

from apps.billing.services import (
    activate_provider_subscription,
)

from apps.billing.subscriptions.selectors import (
    get_subscription_for_merchant,
)

from apps.shopify_integration.exceptions import (
    BillingActivationError,
    InvalidShopifyHMAC,
    MissingShopParameter,
    SubscriptionNotFound,
    UnknownShop,
)

from apps.shopify_integration.selectors import (
    get_store_by_shop_domain,
)

from apps.shopify_integration.validators import (
    verify_shopify_request_hmac,
)

logger = logging.getLogger(__name__)


class ShopifyBillingConfirmView(View):
    """
    Handles Shopify App Subscription approval.
    """

    def get(self, request):
        params = request.GET.dict()

        if not verify_shopify_request_hmac(params):
            logger.warning(
                "shopify.billing.invalid_hmac",
                extra={
                    "shop": params.get("shop"),
                },
            )
            raise InvalidShopifyHMAC()

        shop = params.get("shop")

        if not shop:
            raise MissingShopParameter()

        store = get_store_by_shop_domain(shop)

        if store is None:
            logger.warning(
                "shopify.billing.unknown_shop",
                extra={
                    "shop": shop,
                },
            )
            raise UnknownShop()

        merchant = store.merchant

        subscription = get_subscription_for_merchant(
            merchant,
        )

        if subscription is None:
            logger.warning(
                "shopify.billing.subscription_not_found",
                extra={
                    "merchant_id": str(merchant.id),
                },
            )
            raise SubscriptionNotFound()

        try:
            activate_provider_subscription(
                merchant=merchant,
                subscription=subscription,
            )

        except BillingProviderError as exc:
            logger.exception(
                "shopify.billing.activation_failed",
                extra={
                    "merchant_id": str(merchant.id),
                    "subscription_id": str(subscription.id),
                },
            )

            raise BillingActivationError() from exc

        logger.info(
            "shopify.billing.confirmed",
            extra={
                "merchant_id": str(merchant.id),
                "subscription_id": str(subscription.id),
            },
        )

        return redirect(
            settings.SHOPIFY_AFTER_BILLING_URL,
        )