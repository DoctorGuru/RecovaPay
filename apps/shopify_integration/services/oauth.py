import hashlib
import hmac
import logging

from urllib.parse import urlencode

import requests

from config.settings import base as settings
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction

from apps.merchants.models import Merchant
from apps.shopify_integration.models import ShopifyStore

logger = logging.getLogger(__name__)


# =====================================================
# HELPERS
# =====================================================

def validate_shop_domain(shop: str) -> str:
    """
    Basic Shopify domain validation.
    """

    if not shop:
        raise ValidationError(
            "Shop domain is required."
        )

    shop = shop.strip().lower()

    if not shop.endswith(".myshopify.com"):
        raise ValidationError(
            "Invalid Shopify shop domain."
        )

    return shop


# =====================================================
# INSTALL URL
# =====================================================

def build_install_url(
    *,
    shop: str,
    state: str,
) -> str:
    """
    Build Shopify OAuth install URL.
    """

    shop = validate_shop_domain(shop)

    params = {
        "client_id": settings.SHOPIFY_API_KEY,
        "scope": settings.SHOPIFY_SCOPES,
       "redirect_uri": settings.SHOPIFY_CALLBACK_URL,
        "state": state,
    }

    return (
        f"https://{shop}"
        f"/admin/oauth/authorize?"
        f"{urlencode(params)}"
    )


# =====================================================
# OAUTH HMAC
# =====================================================

def verify_oauth_hmac(
    params: dict,
) -> None:
    """
    Verify Shopify OAuth callback HMAC.
    """

    received_hmac = params.get("hmac")

    if not received_hmac:
        raise PermissionDenied(
            "Missing OAuth HMAC."
        )

    filtered_params = {
        key: value
        for key, value in params.items()
        if key != "hmac"
    }

    message = "&".join(
        f"{k}={v}"
        for k, v in sorted(
            filtered_params.items()
        )
    )

    digest = hmac.new(
        settings.SHOPIFY_API_SECRET.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        digest,
        received_hmac,
    ):
        raise PermissionDenied(
            "Invalid OAuth HMAC."
        )


# =====================================================
# TOKEN EXCHANGE
# =====================================================

def exchange_code_for_token(*,shop: str,code: str,) -> str:
    """
    Exchange OAuth code for access token.
    """

    shop = validate_shop_domain(shop)

    if not code:
        raise ValidationError(
            "OAuth code is required."
        )

    try:

        response = requests.post(
            f"https://{shop}/admin/oauth/access_token",
            json={
                "client_id":
                    settings.SHOPIFY_API_KEY,
                "client_secret":
                    settings.SHOPIFY_API_SECRET,
                "code": code,
            },
            timeout=15,
        )

        if response.status_code >= 400:
            raise ValidationError(
                f"Shopify token exchange failed: "
                f"{response.status_code} - {response.text}"
            )

    except requests.RequestException as exc:

        logger.exception(
            "shopify.oauth.token_exchange_failed",
            extra={
                "shop": shop,
            },
        )

        raise ValidationError(
            "Unable to obtain Shopify access token."
        ) from exc

    data = response.json()

    token = data.get("access_token")

    if not token:
        raise ValidationError(
            "Shopify did not return an access token."
        )

    return token


# =====================================================
# STORE CONNECTION
# =====================================================

@transaction.atomic
def connect_shopify_store(*,merchant: Merchant,shop: str,token: str,) -> ShopifyStore:
    """
    Create or update a merchant's Shopify store.

    Rules:
    - One merchant -> one Shopify store
    - One Shopify store -> one merchant
    - Re-installing updates the existing record
    """

    if not merchant:
        raise ValidationError("Merchant is required.")

    shop = validate_shop_domain(shop)

    existing_shop = (
        ShopifyStore.objects
        .filter(shop_domain=shop)
        .exclude(merchant=merchant)
        .first()
    )

    if existing_shop:
        raise ValidationError(
            "This Shopify store is already connected to another merchant."
        )


    store, created = (
        ShopifyStore.objects.update_or_create(
            merchant=merchant,
            defaults={
                "shop_domain": shop,
                "access_token": token,
                "is_active": True,
                "uninstalled_at": None,
            },
        )
    )

    logger.info(
        "shopify.store.%s",
        "created" if created else "updated",
        extra={
            "merchant_id": str(merchant.id),
            "shop": shop,
        },
    )

    return store