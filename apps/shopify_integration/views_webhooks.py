import json
import logging

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.shopify_integration.models import (
    ShopifyStore,
    ShopifyWebhookEvent,
)

from apps.shopify_integration.services.webhook_events import (
    create_webhook_event,
)

from apps.shopify_integration.validators import (
    verify_shopify_webhook_hmac,
)

from apps.shopify_integration.webhooks.payments import (
    handle_payment_failed,
    handle_payment_success,
)

from apps.shopify_integration.webhooks.orders import (
    handle_order_paid,
    handle_order_cancelled,
    handle_order_refunded,
)

logger = logging.getLogger(__name__)


# =====================================================
# HELPERS
# =====================================================

def get_store(request):
    """
    Resolve Shopify store from webhook headers.
    """

    shop_domain = request.headers.get(
        "X-Shopify-Shop-Domain"
    )

    if not shop_domain:
        return None

    try:
        return ShopifyStore.objects.get(
            shop_domain=shop_domain,
            is_active=True,
        )

    except ShopifyStore.DoesNotExist:
        logger.warning(
            "shopify.webhook.store_not_found",
            extra={
                "shop_domain": shop_domain,
            },
        )
        return None


def verify_request(request):
    """
    Verify Shopify webhook signature.
    """

    hmac_header = request.headers.get(
        "X-Shopify-Hmac-Sha256"
    )

    try:
        verify_shopify_webhook_hmac(
            raw_body=request.body,
            hmac_header=hmac_header,
            secret=settings.SHOPIFY_API_SECRET,
        )

    except PermissionDenied:
        logger.warning(
            "shopify.webhook.invalid_hmac"
        )
        return False

    return True


def parse_payload(request):
    """
    Parse webhook JSON payload.
    """

    try:
        return json.loads(request.body)

    except json.JSONDecodeError:
        logger.warning(
            "shopify.webhook.invalid_json"
        )
        return None


def validate_webhook_request(request):
    """
    Shared validation pipeline.

    Returns:
        (store, payload, error_response)
    """

    if request.method != "POST":
        return None, None, HttpResponse(status=405)

    store = get_store(request)

    if not store:
        return None, None, HttpResponse(status=404)

    if not verify_request(request):
        return None, None, HttpResponse(status=401)

    payload = parse_payload(request)

    if payload is None:
        return None, None, HttpResponse(status=400)

    return store, payload, None


# =====================================================
# UNIFIED SHOPIFY WEBHOOK
# =====================================================

@csrf_exempt
def shopify_webhook(request):

    store, payload, error = validate_webhook_request(
        request
    )

    if error:
        return error

    topic = request.headers.get(
        "X-Shopify-Topic"
    )

    webhook_id = request.headers.get(
        "X-Shopify-Webhook-Id"
    )

    event = None

    if webhook_id:

        event, created = create_webhook_event(
            webhook_id=webhook_id,
            topic=topic,
            shop_domain=store.shop_domain,
            payload=payload,
        )

        # Idempotency protection
        if (
            not created
            and event.status
            == ShopifyWebhookEvent.Status.PROCESSED
        ):
            logger.info(
                "shopify.webhook.duplicate",
                extra={
                    "webhook_id": webhook_id,
                    "topic": topic,
                },
            )

            return HttpResponse(status=200)

    try:

        # -----------------------------------
        # PAYMENT EVENTS
        # -----------------------------------

        if topic == "payments/fail":

            handle_payment_failed(
                store=store,
                data=payload,
            )

        elif topic == "payments/success":

            handle_payment_success(
                store=store,
                data=payload,
            )

        # -----------------------------------
        # ORDER EVENTS
        # -----------------------------------

        elif topic == "orders/paid":

            handle_order_paid(
                store=store,
                data=payload,
            )

        elif topic == "orders/cancelled":

            handle_order_cancelled(
                store=store,
                data=payload,
            )

        elif topic == "refunds/create":

            handle_order_refunded(
                store=store,
                data=payload,
            )

        # -----------------------------------
        # CHECKOUT EVENTS
        # -----------------------------------

        elif topic == "checkouts/update":

            logger.info(
                "shopify.checkout.updated",
                extra={
                    "shop_domain": store.shop_domain,
                },
            )

        # -----------------------------------
        # APP EVENTS
        # -----------------------------------

        elif topic == "app/uninstalled":

            logger.info(
                "shopify.app.uninstalled",
                extra={
                    "shop_domain": store.shop_domain,
                },
            )

            store.mark_uninstalled()

        # -----------------------------------
        # UNKNOWN EVENTS
        # -----------------------------------

        else:

            logger.info(
                "shopify.webhook.unhandled_topic",
                extra={
                    "topic": topic,
                },
            )

        if event:
            event.mark_processed()

    except Exception as exc:

        if event:
            event.mark_failed(str(exc))

        logger.exception(
            "shopify.webhook.processing_failed",
            extra={
                "topic": topic,
                "store_id": str(store.id),
            },
        )

        return HttpResponse(status=500)

    return HttpResponse(status=200)