import json

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.exceptions import PermissionDenied

from apps.shopify_integration.models import ShopifyStore
from apps.shopify_integration.validators import verify_shopify_webhook_hmac

from apps.shopify_integration.webhooks.payments import (
    handle_payment_failed,
    handle_payment_success,
)

from apps.shopify_integration.webhooks.orders import (
    handle_order_paid,
    handle_order_cancelled,
    handle_order_refunded,
)


def _get_store_from_request(request):
    """
    Extract and validate Shopify store from request headers
    """
    shop_domain = request.headers.get("X-Shopify-Shop-Domain")

    if not shop_domain:
        return None

    try:
        return ShopifyStore.objects.get(shop_domain=shop_domain)
    except ShopifyStore.DoesNotExist:
        return None


def _verify_request(request, store):
    """
    Verifies Shopify webhook using HMAC
    """
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256")

    try:
        verify_shopify_webhook_hmac(
            raw_body=request.body,
            hmac_header=hmac_header,
            secret=store.webhook_secret,
        )
    except PermissionDenied:
        return False

    return True


@csrf_exempt
def shopify_payment_failed_webhook(request):
    if request.method != "POST":
        return HttpResponse(status=405)

    store = _get_store_from_request(request)
    if not store:
        return HttpResponse(status=404)

    if not _verify_request(request, store):
        return HttpResponse(status=401)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    handle_payment_failed(store=store, data=data)

    return HttpResponse(status=200)


@csrf_exempt
def shopify_payment_success_webhook(request):
    if request.method != "POST":
        return HttpResponse(status=405)

    store = _get_store_from_request(request)
    if not store:
        return HttpResponse(status=404)

    if not _verify_request(request, store):
        return HttpResponse(status=401)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    handle_payment_success(store=store, data=data)

    return HttpResponse(status=200)


@csrf_exempt
def shopify_orders_webhook(request):
    if request.method != "POST":
        return HttpResponse(status=405)

    store = _get_store_from_request(request)
    if not store:
        return HttpResponse(status=404)

    if not _verify_request(request, store):
        return HttpResponse(status=401)

    topic = request.headers.get("X-Shopify-Topic")

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    # Route by topic
    if topic == "orders/paid":
        handle_order_paid(store=store, data=data)

    elif topic == "orders/cancelled":
        handle_order_cancelled(store=store, data=data)

    elif topic == "orders/fulfilled":
        # Not needed for recovery, safe to ignore
        pass

    elif topic == "orders/refunded":
        handle_order_refunded(store=store, data=data)

    # Always return 200 to Shopify once processed
    return HttpResponse(status=200)