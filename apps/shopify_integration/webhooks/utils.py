from apps.shopify_integration.models import ShopifyWebhookEvent


def create_event_or_skip(*, webhook_id, topic, shop, payload):
    event, created = ShopifyWebhookEvent.objects.get_or_create(
        webhook_id=webhook_id,
        defaults={
            "topic": topic,
            "shop_domain": shop,
            "payload": payload,
        },
    )
    return event, created



