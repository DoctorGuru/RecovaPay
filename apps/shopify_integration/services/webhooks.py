import requests

from config.settings import base as settings

WEBHOOKS = {
    "app/uninstalled",
}


import logging

logger = logging.getLogger(__name__)


def register_all_webhooks(store):
    """
    Register all required Shopify webhooks.

    Safe to run multiple times.
    """

    existing = fetch_existing_webhooks(store)

    existing_topics = {
        webhook["topic"]
        for webhook in existing
    }

    successful = []
    failed = []

    for topic in WEBHOOKS:

        if topic in existing_topics:
            successful.append(topic)
            continue

        try:
            register_webhook(
                store=store,
                topic=topic,
            )

            successful.append(topic)

        except Exception as exc:

            logger.exception(
                "shopify.webhook.registration_failed",
                extra={
                    "shop": store.shop_domain,
                    "topic": topic,
                },
            )

            failed.append(topic)

    logger.info(
        "shopify.webhooks.summary",
        extra={
            "shop": store.shop_domain,
            "registered": successful,
            "failed": failed,
        },
    )

    return {
        "registered": successful,
        "failed": failed,
    }



def fetch_existing_webhooks(store):
    """
    Retrieve currently registered webhooks.
    """

    response = requests.get(
        (
            f"https://{store.shop_domain}"
            f"/admin/api/"
            f"{settings.SHOPIFY_API_VERSION}"
            f"/webhooks.json"
        ),
        headers={
            "X-Shopify-Access-Token":
                store.access_token,
        },
        timeout=10,
    )

    response.raise_for_status()

    return response.json().get(
        "webhooks",
        [],
    )


def register_webhook(
    *,
    store,
    topic,
):
    """
    Register a single webhook.
    """

    address = (
        f"{settings.SHOPIFY_APP_URL}"
        "/internal/shopify/webhooks/"
    )

    payload = {
        "webhook": {
            "topic": topic,
            "address": address,
            "format": "json",
        }
    }

    response = requests.post(
        (
            f"https://{store.shop_domain}"
            f"/admin/api/"
            f"{settings.SHOPIFY_API_VERSION}"
            f"/webhooks.json"
        ),
        json=payload,
        headers={
            "X-Shopify-Access-Token": store.access_token,
        },
        timeout=10,
    )

    if response.status_code >= 400:
        logger.error(
            "shopify.webhook.failed",
            extra={
                "topic": topic,
                "status": response.status_code,
                "response": response.text,
            },
        )

    response.raise_for_status()