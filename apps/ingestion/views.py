import json
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.ingestion.services import (
    UnsupportedPlatformError,
    process_payment_failure,
    process_payment_success,
)
from apps.merchants.models import Merchant

logger = logging.getLogger(__name__)


@csrf_exempt
def ingest_shopify(request):
    """
    Shopify webhook ingestion endpoint.
    """

    if request.method != "POST":
        return HttpResponse(status=405)

    # -----------------------------------
    # PARSE JSON PAYLOAD
    # -----------------------------------
    try:
        payload = json.loads(request.body)

    except json.JSONDecodeError:
        logger.warning(
            "ingestion.shopify.invalid_json"
        )
        return HttpResponse(status=400)

    # -----------------------------------
    # RESOLVE MERCHANT
    # -----------------------------------
    shop_domain = request.headers.get(
        "X-Shopify-Shop-Domain"
    )

    if not shop_domain:
        logger.warning(
            "ingestion.shopify.missing_shop_domain"
        )
        return HttpResponse(status=400)

    merchant = Merchant.objects.filter(
        metadata__shop_domain=shop_domain
    ).first()

    if not merchant:
        logger.warning(
            "ingestion.shopify.merchant_not_found",
            extra={
                "shop_domain": shop_domain,
            },
        )
        return HttpResponse(status=404)

    # -----------------------------------
    # PROCESS WEBHOOK
    # -----------------------------------
    try:

        process_payment_failure(
            platform="shopify",
            merchant=merchant,
            payload=payload,
        )

        process_payment_success(
            platform="shopify",
            merchant=merchant,
            payload=payload,
        )

    except UnsupportedPlatformError:
        logger.exception(
            "ingestion.shopify.unsupported_platform"
        )
        return HttpResponse(status=400)

    except Exception:
        logger.exception(
            "ingestion.shopify.processing_failed",
            extra={
                "merchant_id": str(merchant.id),
                "shop_domain": shop_domain,
            },
        )
        return HttpResponse(status=500)

    return HttpResponse(status=200)