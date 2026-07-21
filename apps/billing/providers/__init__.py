from apps.billing.providers.exceptions import BillingProviderError

from apps.billing.models import BillingProvider
from apps.billing.providers.shopify import ShopifyBillingProvider



PROVIDERS = {
    BillingProvider.SHOPIFY: ShopifyBillingProvider(),
}


def get_provider(provider_name: str):
    """
    Returns a billing provider implementation.
    """

    try:
        return PROVIDERS[provider_name.lower()]
    except KeyError as exc:
        raise BillingProviderError(
            f"Unsupported billing provider: {provider_name}"
        ) from exc