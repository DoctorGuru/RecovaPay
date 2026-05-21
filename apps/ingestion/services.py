import logging

from django.db import transaction

from apps.ingestion.adapters import ADAPTERS
from apps.payments.services import (
    handle_failed_payment,
    handle_payment_success,
)

logger = logging.getLogger(__name__)


class UnsupportedPlatformError(Exception):
    pass


class InvalidPayloadError(Exception):
    pass


def get_adapter(platform: str):
    """
    Resolve ingestion adapter for a platform.
    """

    adapter = ADAPTERS.get(platform)

    if not adapter:
        raise UnsupportedPlatformError(
            f"Unsupported platform: {platform}"
        )

    return adapter


def process_payment_failure(*, platform: str, merchant, payload: dict):
    """
    Process failed payment webhook/event.

    Flow:
    adapter -> validation -> normalization -> payments -> recovery

    Guarantees:
    - atomic writes
    - safe logging
    - idempotency delegated to payments layer
    """

    adapter = get_adapter(platform)

    # -----------------------------------
    # FAILURE DETECTION
    # -----------------------------------
    try:
        if not adapter.is_failed_payment(payload):
            logger.debug(
                "ingestion.failure.skipped.not_failed_payment",
                extra={
                    "platform": platform,
                },
            )
            return None

    except Exception as exc:
        logger.warning(
            "ingestion.failure_detection_error",
            extra={
                "platform": platform,
                "error": str(exc),
            },
            exc_info=True,
        )
        return None

    # -----------------------------------
    # NORMALIZATION
    # -----------------------------------
    try:
        event = adapter.extract_payment_failure(payload)

    except Exception as exc:
        logger.error(
            "ingestion.failure.normalization_failed",
            extra={
                "platform": platform,
                "error": str(exc),
            },
            exc_info=True,
        )
        return None

    # -----------------------------------
    # CONTACT VALIDATION
    # -----------------------------------
    if not event.email and not event.phone:
        logger.info(
            "ingestion.failure.skipped.no_contact",
            extra={
                "platform": platform,
                "external_id": getattr(event, "external_id", None),
            },
        )
        return None

    # -----------------------------------
    # PROCESS PAYMENT FAILURE
    # -----------------------------------
    try:
        with transaction.atomic():

            payment = handle_failed_payment(
                event=event,
                merchant=merchant,
            )

        logger.info(
            "ingestion.failure.processed",
            extra={
                "platform": platform,
                "merchant_id": str(merchant.id),
                "external_id": getattr(event, "external_id", None),
                "payment_id": getattr(payment, "id", None),
            },
        )

        return payment

    except Exception as exc:
        logger.error(
            "ingestion.failure.processing_failed",
            extra={
                "platform": platform,
                "merchant_id": str(merchant.id),
                "external_id": getattr(event, "external_id", None),
                "error": str(exc),
            },
            exc_info=True,
        )

        raise


def process_payment_success(*, platform: str, merchant, payload: dict):
    """
    Process successful payment webhook/event.
    """

    adapter = get_adapter(platform)

    # -----------------------------------
    # SUCCESS DETECTION
    # -----------------------------------
    try:
        if not hasattr(adapter, "is_successful_payment"):
            logger.debug(
                "ingestion.success.skipped.adapter_unsupported",
                extra={
                    "platform": platform,
                },
            )
            return None

        if not adapter.is_successful_payment(payload):
            logger.debug(
                "ingestion.success.skipped.not_successful_payment",
                extra={
                    "platform": platform,
                },
            )
            return None

    except Exception as exc:
        logger.warning(
            "ingestion.success_detection_error",
            extra={
                "platform": platform,
                "error": str(exc),
            },
            exc_info=True,
        )
        return None

    # -----------------------------------
    # NORMALIZATION
    # -----------------------------------
    try:
        event = adapter.extract_payment_success(payload)

    except Exception as exc:
        logger.error(
            "ingestion.success.normalization_failed",
            extra={
                "platform": platform,
                "error": str(exc),
            },
            exc_info=True,
        )
        return None

    # -----------------------------------
    # PROCESS PAYMENT SUCCESS
    # -----------------------------------
    try:
        with transaction.atomic():

            payment = handle_payment_success(
                event=event,
                merchant=merchant,
            )

        logger.info(
            "ingestion.success.processed",
            extra={
                "platform": platform,
                "merchant_id": str(merchant.id),
                "external_id": getattr(event, "external_id", None),
                "payment_id": getattr(payment, "id", None),
            },
        )

        return payment

    except Exception as exc:
        logger.error(
            "ingestion.success.processing_failed",
            extra={
                "platform": platform,
                "merchant_id": str(merchant.id),
                "external_id": getattr(event, "external_id", None),
                "error": str(exc),
            },
            exc_info=True,
        )

        raise