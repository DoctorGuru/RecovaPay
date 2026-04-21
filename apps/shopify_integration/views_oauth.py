from django.http import HttpResponseRedirect, HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.merchants.models import Merchant
from apps.shopify_integration.services.oauth import (
    build_install_url,
    verify_oauth_hmac,
    exchange_code_for_token,
    connect_shopify_store,
)
from apps.shopify_integration.services.webhooks import register_all_webhooks


# ---------------------------------------------------
# Install Entry Point
# ---------------------------------------------------

def install(request):
    shop = request.GET.get("shop")
    merchant_id = request.GET.get("merchant_id")

    if not shop or not merchant_id:
        return HttpResponseBadRequest("Missing shop or merchant_id.")

    merchant = get_object_or_404(Merchant, id=merchant_id)

    # Use merchant.id as state for CSRF-style protection
    state = str(merchant.id)

    install_url = build_install_url(shop=shop, state=state)

    return HttpResponseRedirect(install_url)


# ---------------------------------------------------
# OAuth Callback
# ---------------------------------------------------

@csrf_exempt
@transaction.atomic
def callback(request):
    params = request.GET.dict()

    try:
        shop = params.get("shop")
        state = params.get("state")
        code = params.get("code")

        if not shop or not state or not code:
            return HttpResponseBadRequest("Missing required OAuth parameters.")

        # Verify HMAC before doing anything
        verify_oauth_hmac(params.copy())

        merchant = get_object_or_404(Merchant, id=state)

        # Exchange temporary code for permanent access token
        token = exchange_code_for_token(shop=shop, code=code)

        # Link store to merchant
        store = connect_shopify_store(
            merchant=merchant,
            shop=shop,
            token=token,
        )

        # Register required webhooks
        register_all_webhooks(store)

    except PermissionDenied:
        return HttpResponseBadRequest("Invalid HMAC.")
    except ValidationError as e:
        return HttpResponseBadRequest(str(e))
    except Exception:
        return HttpResponseBadRequest("OAuth process failed.")

    return HttpResponseRedirect("/dashboard")