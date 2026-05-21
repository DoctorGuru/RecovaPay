import base64
import hashlib
import hmac

from django.core.exceptions import PermissionDenied


def verify_shopify_webhook_hmac(
    *,
    raw_body: bytes,
    hmac_header: str,
    secret: str,
) -> None:
    """
    Verifies Shopify webhook signature using HMAC-SHA256.

    Uses per-store secret (multi-tenant safe).
    """

    if not hmac_header:
        raise PermissionDenied("Missing Shopify HMAC header.")

    if not raw_body:
        raise PermissionDenied("Empty webhook body.")

    digest = hmac.new(
        secret.encode(),
        raw_body,
        hashlib.sha256,
    ).digest()

    computed_signature = base64.b64encode(digest).decode()

    if not hmac.compare_digest(computed_signature, hmac_header):
        raise PermissionDenied("Invalid Shopify webhook signature.")