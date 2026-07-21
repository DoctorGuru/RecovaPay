from django.utils import timezone

from apps.shopify_integration.models import ShopifyStore


def app_uninstalled(
    payload,
    shop_domain,
    webhook_id,
):
    """
    Handle Shopify app uninstall.

    Shopify sends this webhook when a merchant
    removes the app from their store.
    """

    store = ShopifyStore.objects.filter(
        shop_domain=shop_domain
    ).first()

    if not store:
        return

    store.is_active = False
    store.uninstalled_at = timezone.now()

    store.save(
        update_fields=[
            "is_active",
            "uninstalled_at",
        ]
    )