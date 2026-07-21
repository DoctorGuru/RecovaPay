from apps.merchants.models import (
    Merchant,
    MerchantSettings,
)


def create_shopify_merchant(
    *,
    shop_domain: str,
):
    merchant = Merchant.objects.create(
        name=shop_domain,
        email=None,
        is_active=True,
    )

    MerchantSettings.objects.create(
        merchant=merchant
    )

    return merchant