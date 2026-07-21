from apps.shopify_integration.models import (
    ShopifyStore,
)


STORE_QS = ShopifyStore.objects.select_related(
    "merchant",
)


def get_store_by_shop_domain(
    shop_domain,
):
    """
    Returns a Shopify store by its shop domain.
    """

    return STORE_QS.filter(
        shop_domain=shop_domain,
        is_active=True,
    ).first()