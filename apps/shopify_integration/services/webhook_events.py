from django.db import IntegrityError

from apps.shopify_integration.models import (
    ShopifyWebhookEvent,
)


def create_webhook_event(
    *,
    webhook_id: str,
    topic: str,
    shop_domain: str,
    payload: dict,
):
    """
    Creates webhook event.

    Returns:
        (event, created)
    """

    try:
        event = ShopifyWebhookEvent.objects.create(
            webhook_id=webhook_id,
            topic=topic,
            shop_domain=shop_domain,
            payload=payload,
        )

        return event, True

    except IntegrityError:

        event = ShopifyWebhookEvent.objects.get(
            webhook_id=webhook_id
        )

        return event, False