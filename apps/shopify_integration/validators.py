import base64
import hashlib
import hmac

from django.conf import settings
from django.core.exceptions import PermissionDenied


def verify_shopify_webhook_hmac(*, raw_body: bytes, hmac_header: str) -> None:
    """
    Verifies Shopify webhook signature using HMAC-SHA256.

    Shopify sends the signature in the header:
    X-Shopify-Hmac-Sha256

    The signature is:
        base64(HMAC_SHA256(raw_body, SHOPIFY_WEBHOOK_SECRET))
    """

    if not hmac_header:
        raise PermissionDenied("Missing Shopify HMAC header.")

    if not raw_body:
        raise PermissionDenied("Empty webhook body.")

    digest = hmac.new(
        settings.SHOPIFY_WEBHOOK_SECRET.encode(),
        raw_body,
        hashlib.sha256,
    ).digest()

    computed_signature = base64.b64encode(digest).decode()

    if not hmac.compare_digest(computed_signature, hmac_header):
        raise PermissionDenied("Invalid Shopify webhook signature.")