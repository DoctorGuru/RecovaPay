from django.db import transaction
from django.utils import timezone

from apps.shopify_integration.models import ShopifyStore
from apps.merchants.models import Merchant


@transaction.atomic
def handle_shopify_uninstall(*, shop_domain: str) -> None:
    """
    Handles Shopify app uninstall event.

    Idempotent:
    - Safe if webhook is delivered multiple times.
    """

    try:
        store = ShopifyStore.objects.select_related("merchant").get(
            shop_domain=shop_domain
        )
    except ShopifyStore.DoesNotExist:
        return

    if not store.is_active:
        return  

    merchant: Merchant = store.merchant

    
    store.is_active = False
    store.uninstalled_at = timezone.now()
    store.save(update_fields=["is_active", "uninstalled_at"])

    
    merchant.is_shopify_connected = False
    merchant.save(update_fields=["is_shopify_connected"])


    merchant.billing_active = False
    merchant.save(update_fields=["billing_active"])