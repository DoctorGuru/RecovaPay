import json
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.shopify_integration.validators import verify_shopify_hmac
from apps.shopify_integration.webhooks.checkouts import checkout_update
from apps.shopify_integration.webhooks.orders import order_paid
from apps.shopify_integration.webhooks.payments import payment_failed


HANDLERS = {
    "checkouts/update": checkout_update,
    "orders/paid": order_paid,
    "payments/fail": payment_failed,
}


@csrf_exempt
def shopify_webhook(request):
    raw_body = request.body

    verify_shopify_hmac(
        raw_body,
        request.headers.get("X-Shopify-Hmac-Sha256"),
    )

    topic = request.headers.get("X-Shopify-Topic")
    shop = request.headers.get("X-Shopify-Shop-Domain")
    webhook_id = request.headers.get("X-Shopify-Webhook-Id")

    handler = HANDLERS.get(topic)
    if not handler:
        return HttpResponse(status=200)

    payload = json.loads(raw_body.decode())
    handler(payload, shop, webhook_id)

    return HttpResponse(status=200)
