import json

from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied

from apps.shopify_integration.validators import verify_shopify_webhook_hmac
from apps.shopify_integration.services.uninstall import handle_shopify_uninstall

# Import webhook handlers
from apps.shopify_integration.webhooks.orders import order_paid
from apps.shopify_integration.webhooks.checkouts import checkout_update
from apps.shopify_integration.webhooks.payments import payment_failed


@csrf_exempt
@require_POST
def shopify_webhook(request):
    """
    Main Shopify webhook endpoint.

    Handles:
    - app/uninstalled
    - orders/paid
    - checkouts/update
    - payments/fail

    Must return 200 quickly to prevent Shopify retries.
    """

    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256")
    topic = request.headers.get("X-Shopify-Topic")
    shop_domain = request.headers.get("X-Shopify-Shop-Domain")

    # --- Basic validation ---
    if not hmac_header or not topic:
        return HttpResponseBadRequest("Missing required headers.")

    # --- Verify webhook authenticity ---
    try:
        verify_shopify_webhook_hmac(
            raw_body=request.body,
            hmac_header=hmac_header,
        )
    except PermissionDenied:
        return HttpResponseBadRequest("Invalid HMAC.")

    # --- Parse payload safely ---
    try:
        payload = json.loads(request.body.decode())
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON payload.")

    # --- ROUTING ---
    try:
        if topic == "app/uninstalled":
            if shop_domain:
                handle_shopify_uninstall(shop_domain=shop_domain)

        elif topic == "orders/paid":
            order_paid(payload=payload, shop=shop_domain)

        elif topic == "checkouts/update":
            checkout_update(payload=payload, shop=shop_domain)

        elif topic == "payments/fail":
            payment_failed(payload=payload, shop=shop_domain)

    except Exception:
        
        # Log this in production
        return HttpResponse("Webhook processing error", status=200)

    return HttpResponse("OK", status=200)