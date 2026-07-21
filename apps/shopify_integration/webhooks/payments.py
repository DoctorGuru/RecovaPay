from apps.ingestion.services import (
    process_payment_failure,
    process_payment_success,
)


def handle_payment_failed(*, store, data):
    """
    Shopify failed payment webhook.
    Delegates to ingestion layer.
    """

    return process_payment_failure(
        platform="shopify",
        merchant=store.merchant,
        payload=data,
    )


def handle_payment_success(*, store, data):
    """
    Shopify successful payment webhook.
    Delegates to ingestion layer.
    """

    return process_payment_success(
        platform="shopify",
        merchant=store.merchant,
        payload=data,
    )