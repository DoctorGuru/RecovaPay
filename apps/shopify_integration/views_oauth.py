import logging

from django.db import transaction
from django.http import (
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseRedirect,
)

from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)

from apps.merchants.models import Merchant
from apps.shopify_integration.services.customers import sync_all_customers
from apps.shopify_integration.services.shop import sync_shop
from apps.shopify_integration.services.oauth import (
    build_install_url,
    verify_oauth_hmac,
    exchange_code_for_token,
    connect_shopify_store,
)

from apps.shopify_integration.services.webhooks import (
    register_all_webhooks,
)

logger = logging.getLogger(__name__)


def post_install_tasks(store):
    """
    Run background post-install tasks.
    """

    try:
        register_all_webhooks(store)
    except Exception:
        logger.exception(
            "shopify.webhook.registration.failed",
            extra={
                "shop": store.shop_domain,
            },
        )

    try:
        sync_all_customers(store)
    except Exception:
        logger.exception(
            "shopify.customer.sync.failed",
            extra={
                "shop": store.shop_domain,
            },
        )
# =====================================================
# INSTALL
# =====================================================

def install(request):
    """
    Start Shopify OAuth installation flow.
    """

    shop = request.GET.get("shop")
    merchant_id = request.GET.get("merchant_id")

    if not shop or not merchant_id:
        return HttpResponseBadRequest(
            "Missing shop or merchant_id."
        )

    merchant = get_object_or_404(
        Merchant,
        id=merchant_id,
    )

    state = str(merchant.id)

    install_url = build_install_url(
        shop=shop,
        state=state,
    )

    logger.info(
        "shopify.install.started",
        extra={
            "merchant_id": str(merchant.id),
            "shop": shop,
        },
    )

    return HttpResponseRedirect(
        install_url
    )


# =====================================================
# OAUTH CALLBACK
# =====================================================

@csrf_exempt
def callback(request):
    """
    Shopify OAuth callback.
    """

    params = request.GET.dict()

    shop = params.get("shop")
    state = params.get("state")
    code = params.get("code")

    if not shop or not state or not code:
        return HttpResponseBadRequest(
            "Missing required OAuth parameters."
        )

    try:

        verify_oauth_hmac(
            params.copy()
        )

        merchant = get_object_or_404(
            Merchant,
            id=state,
        )

        token = exchange_code_for_token(
            shop=shop,
            code=code,
        )

        with transaction.atomic():

            store = connect_shopify_store(
                merchant=merchant,
                shop=shop,
                token=token,
            )
            sync_shop(store)
            #sync_all_customers(store) 

            transaction.on_commit(
                lambda: post_install_tasks(store)
            )
        logger.info(
            "shopify.install.completed",
            extra={
                "merchant_id": str(merchant.id),
                "shop": shop,
                "store_id": str(store.id),
            },
        )

    except PermissionDenied:

        logger.warning(
            "shopify.oauth.invalid_hmac",
            extra={
                "shop": shop,
            },
        )

        return HttpResponseBadRequest(
            "Invalid HMAC."
        )

    except ValidationError as exc:

        logger.warning(
            "shopify.oauth.validation_error",
            extra={
                "shop": shop,
                "error": str(exc),
            },
        )

        return HttpResponseBadRequest(
            str(exc)
        )

    except Exception:

        logger.exception(
            "shopify.oauth.failed",
            extra={
                "shop": shop,
                "merchant_id": state,
            },
        )

        return HttpResponseBadRequest(
            "OAuth process failed."
        )

    return HttpResponse(
        "Shopify store connected successfully!"
    )