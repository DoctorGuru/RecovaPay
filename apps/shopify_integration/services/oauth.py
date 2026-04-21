import hmac
import hashlib
import requests
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.shopify_integration.models import ShopifyStore
from apps.merchants.models import Merchant


# ---------------------------------------------------
# Install URL Builder
# ---------------------------------------------------

def build_install_url(shop: str, state: str) -> str:
    """
    Builds Shopify OAuth install URL.
    """

    if not shop:
        raise ValidationError("Shop domain is required.")

    params = {
        "client_id": settings.SHOPIFY_API_KEY,
        "scope": settings.SHOPIFY_SCOPES,
        "redirect_uri": f"{settings.SHOPIFY_APP_URL}/shopify/callback/",
        "state": state,
    }

    return f"https://{shop}/admin/oauth/authorize?{urlencode(params)}"


# ---------------------------------------------------
# HMAC Verification
# ---------------------------------------------------

def verify_oauth_hmac(params: dict) -> None:
    """
    Verifies Shopify OAuth callback HMAC.
    Raises PermissionDenied if invalid.
    """

    hmac_from_shopify = params.get("hmac")

    if not hmac_from_shopify:
        raise PermissionDenied("Missing OAuth HMAC.")

    # Do NOT mutate original params
    filtered_params = {
        k: v for k, v in params.items()
        if k != "hmac"
    }

    message = "&".join(
        f"{k}={v}" for k, v in sorted(filtered_params.items())
    )

    digest = hmac.new(
        settings.SHOPIFY_API_SECRET.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(digest, hmac_from_shopify):
        raise PermissionDenied("Invalid OAuth HMAC.")


# ---------------------------------------------------
# Token Exchange
# ---------------------------------------------------

def exchange_code_for_token(shop: str, code: str) -> str:
    """
    Exchanges temporary OAuth code for permanent access token.
    """

    if not shop or not code:
        raise ValidationError("Shop and code are required.")

    response = requests.post(
        f"https://{shop}/admin/oauth/access_token",
        json={
            "client_id": settings.SHOPIFY_API_KEY,
            "client_secret": settings.SHOPIFY_API_SECRET,
            "code": code,
        },
        timeout=10,
    )

    response.raise_for_status()

    data = response.json()

    if "access_token" not in data:
        raise ValidationError("Failed to obtain access token.")

    return data["access_token"]


# ---------------------------------------------------
# Store Connection
# ---------------------------------------------------

@transaction.atomic
def connect_shopify_store(*, merchant: Merchant, shop: str, token: str) -> ShopifyStore:
    """
    Creates or updates ShopifyStore and links it to Merchant.
    """

    if not merchant:
        raise ValidationError("Merchant is required.")

    store, _ = ShopifyStore.objects.update_or_create(
        shop_domain=shop,
        defaults={
            "merchant": merchant,
            "access_token": token,
            "is_active": True,
        },
    )

    return store