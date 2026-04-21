import requests
from django.conf import settings


WEBHOOK_TOPICS = [
    "checkouts/update",
    "orders/paid",
    "payments/fail",
    "app/uninstalled", 
]


def register_all_webhooks(store) -> None:
    """
    Registers all required Shopify webhooks for a store.
    Idempotent: avoids duplicate webhook creation.
    """
    existing = fetch_existing_webhooks(store)

    existing_topics = {
        webhook["topic"] for webhook in existing
    }

    for topic in WEBHOOK_TOPICS:
        if topic not in existing_topics:
            register_webhook(store, topic)


def fetch_existing_webhooks(store):
    response = requests.get(
        f"https://{store.shop_domain}/admin/api/{settings.SHOPIFY_API_VERSION}/webhooks.json",
        headers={
            "X-Shopify-Access-Token": store.access_token,
        },
        timeout=10,
    )

    response.raise_for_status()
    return response.json().get("webhooks", [])


def register_webhook(store, topic: str) -> None:
    payload = {
        "webhook": {
            "topic": topic,
            "address": f"{settings.SHOPIFY_APP_URL}/webhooks/shopify/",
            "format": "json",
        }
    }

    response = requests.post(
        f"https://{store.shop_domain}/admin/api/{settings.SHOPIFY_API_VERSION}/webhooks.json",
        json=payload,
        headers={
            "X-Shopify-Access-Token": store.access_token,
        },
        timeout=10,
    )

    response.raise_for_status()