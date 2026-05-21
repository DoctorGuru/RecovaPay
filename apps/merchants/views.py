import json
import logging

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.ingestion.services import process_event, upsert_merchant
from apps.shopify_integration.validators import verify_shopify_webhook_hmac

logger = logging.getLogger(__name__)


# -----------------------------
# Helpers
# -----------------------------
def _bad_request(message="Invalid request"):
    return JsonResponse({"error": message}, status=400)


def _server_error():
    return JsonResponse({"error": "Internal server error"}, status=500)


# -----------------------------
# Shopify Webhook (FAILED PAYMENT)
# -----------------------------
@csrf_exempt
def shopify_webhook(request):
    """
    Unified Shopify webhook endpoint.

    Handles:
    - payment failures (primary)
    - safe to extend for other topics later
    """

    if request.method != "POST":
        return HttpResponse(status=405)

    raw_body = request.body

    # ------------------------
    # VERIFY HMAC (CRITICAL)
    # ------------------------
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256")

    try:
        verify_shopify_webhook_hmac(
            raw_body=raw_body,
            hmac_header=hmac_header,
        )
    except Exception as e:
        logger.warning(
            "shopify.webhook.invalid_hmac",
            extra={"error": str(e)},
        )
        return HttpResponse(status=401)

    # ------------------------
    # PARSE PAYLOAD
    # ------------------------
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        return _bad_request("Invalid JSON payload")

    shop_domain = request.headers.get("X-Shopify-Shop-Domain")

    if not shop_domain:
        return _bad_request("Missing shop domain")

    # ------------------------
    # UPSERT MERCHANT
    # ------------------------
    try:
        merchant = upsert_merchant(
            shop_domain=shop_domain,
            name=payload.get("shop_name"),
            email=payload.get("email"),
        )
    except Exception as e:
        logger.error(
            "shopify.webhook.merchant_error",
            extra={"error": str(e)},
        )
        return _server_error()

    # ------------------------
    # PROCESS EVENT
    # ------------------------
    try:
        processed = process_event(
            platform="shopify",
            merchant=merchant,
            payload=payload,
        )

        logger.info(
            "shopify.webhook.processed",
            extra={
                "merchant_id": str(merchant.id),
                "processed": bool(processed),
            },
        )

    except Exception as e:
        logger.error(
            "shopify.webhook.processing_failed",
            extra={
                "merchant_id": str(merchant.id),
                "error": str(e),
            },
        )
        return _server_error()

    return HttpResponse(status=200)