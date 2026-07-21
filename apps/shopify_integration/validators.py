import base64
import hashlib
import hmac
import time
from urllib.parse import urlencode

from config.settings import base as settings

MAX_REQUEST_AGE = 300  # 5 minutes


from django.core.exceptions import PermissionDenied


def verify_shopify_webhook_hmac(
    *,
    raw_body: bytes,
    hmac_header: str,
    secret: str,
) -> None:
    """
    Verify Shopify webhook signature.

    Shopify computes:

        base64(
            HMAC_SHA256(
                app_secret,
                raw_body
            )
        )

    Raises:
        PermissionDenied
    """

    if not secret:
        raise PermissionDenied(
            "Missing Shopify secret."
        )

    if not hmac_header:
        raise PermissionDenied(
            "Missing Shopify HMAC header."
        )

    if not raw_body:
        raise PermissionDenied(
            "Empty webhook body."
        )

    digest = hmac.new(
        key=secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).digest()

    expected_signature = (
        base64.b64encode(digest)
        .decode("utf-8")
        .strip()
    )

    received_signature = (
        hmac_header.strip()
    )

    if not hmac.compare_digest(
        expected_signature,
        received_signature,
    ):
        raise PermissionDenied(
            "Invalid Shopify webhook signature."
        )
    

def verify_shopify_request_hmac(
    params: dict[str, str],
) -> bool:
    """
    Verify the HMAC signature on Shopify OAuth and Billing
    callback requests.

    Shopify signs every query parameter except "hmac" and
    "signature". This function also validates the request
    timestamp to prevent replay attacks.

    Returns:
        True if the request is authentic.
        False otherwise.
    """

    if not params:
        return False

    params = params.copy()

    received_hmac = params.pop(
        "hmac",
        None,
    )

    if not received_hmac:
        return False

    params.pop(
        "signature",
        None,
    )

    timestamp = params.get("timestamp")

    if timestamp is None:
        return False

    try:
        timestamp = int(timestamp)

    except (TypeError, ValueError):
        return False


    if abs(time.time() - timestamp) > MAX_REQUEST_AGE:
        return False


    message = urlencode(
        sorted(params.items()),
    )

    calculated_hmac = hmac.new(
        key=settings.SHOPIFY_API_SECRET.encode("utf-8"),
        msg=message.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(
        calculated_hmac,
        received_hmac,
    )