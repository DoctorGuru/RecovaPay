import json
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.shopify_integration.models import (
    ShopifyWebhookEvent,
)
from apps.shopify_integration.validators import (
    verify_shopify_hmac,
)

from apps.shopify_integration.webhooks.checkouts import (
    checkout_update,
)
from apps.shopify_integration.webhooks.orders import (
    order_paid,
)
from apps.shopify_integration.webhooks.payments import (
    payment_failed,
)
from apps.shopify_integration.webhooks.uninstall import (
    app_uninstalled,
)

logger = logging.getLogger(__name__)


HANDLERS = {
    "checkouts/update": checkout_update,
    "orders/paid": order_paid,
    "payments/fail": payment_failed,
    "app/uninstalled": app_uninstalled,
}


@csrf_exempt
def shopify_webhook(request):
    """
    Central Shopify webhook endpoint.

    Handles:
    - HMAC verification
    - Idempotency
    - Dispatching to handlers
    """

    raw_body = request.body

    verify_shopify_hmac(raw_body,
        request.headers.get(
            "X-Shopify-Hmac-Sha256"
        ),
    )

    topic = request.headers.get("X-Shopify-Topic")
    shop = request.headers.get("X-Shopify-Shop-Domain")
    webhook_id = request.headers.get("X-Shopify-Webhook-Id")

    # Safety fallback
    if not webhook_id:
        return HttpResponse(status=400)

    # Idempotency
    existing = ShopifyWebhookEvent.objects.filter(webhook_id=webhook_id).first()

    if existing:
        return HttpResponse(status=200)

    payload = json.loads(raw_body.decode())

    event = ShopifyWebhookEvent.objects.create(
        webhook_id=webhook_id,
        topic=topic,
        shop_domain=shop,
        payload=payload,
    )

    handler = HANDLERS.get(topic)

    if not handler:
        event.mark_processed()
        return HttpResponse(status=200)

    try:

        handler(
            payload,
            shop,
            webhook_id,
        )

        event.mark_processed()

    except Exception as exc:

        logger.exception("Shopify webhook processing failed.")
        event.mark_failed(str(exc))

        raise

    return HttpResponse(status=200)