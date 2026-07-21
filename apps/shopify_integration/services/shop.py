import logging

import requests

from django.conf import settings
from django.core.exceptions import ValidationError

from apps.shopify_integration.models import ShopifyStore


logger = logging.getLogger(__name__)


def fetch_shop_info(store: ShopifyStore) -> dict:
    """
    Fetch shop information from Shopify.

    Returns the 'shop' object.
    """

    response = requests.get(
        (
            f"https://{store.shop_domain}"
            f"/admin/api/"
            f"{settings.SHOPIFY_API_VERSION}"
            "/shop.json"
        ),
        headers={
            "X-Shopify-Access-Token": store.access_token,
        },
        timeout=15,
    )

    if response.status_code >= 400:

        logger.error(
            "shopify.shop.fetch_failed",
            extra={
                "shop": store.shop_domain,
                "status": response.status_code,
                "response": response.text,
            },
        )

    response.raise_for_status()

    return response.json()["shop"]


def sync_shop(store: ShopifyStore) -> ShopifyStore:
    """
    Synchronize Shopify shop information
    into our database.
    """

    try:

        shop = fetch_shop_info(store)

        store.shop_id = shop["id"]
        store.shop_name = shop["name"]
        store.shop_domain = shop["domain"]
        store.myshopify_domain = shop["myshopify_domain"]

        store.email = shop.get("email", "")
        store.owner = shop.get("shop_owner", "")
        store.phone = shop.get("phone", "")

        store.currency = shop.get("currency", "")
        store.country = shop.get("country_name", "")
        store.timezone = shop.get("iana_timezone", "")

        plan = shop.get("plan_name")

        if not plan:
            plan = shop.get("plan_display_name", "")

        store.plan_name = plan

        store.save()

        logger.info(
            "shopify.shop.synced",
            extra={
                "shop": store.shop_domain,
            },
        )

        return store

    except requests.RequestException as exc:

        logger.exception(
            "shopify.shop.sync_failed",
            extra={
                "shop": store.shop_domain,
            },
        )

        raise ValidationError(
            "Unable to synchronize Shopify shop."
        ) from exc