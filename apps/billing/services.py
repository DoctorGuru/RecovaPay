import logging
from decimal import Decimal

from django.db import transaction

from apps.billing.models import (
    BillingStatus,
)

from apps.billing.providers import (
    get_provider,
)

from apps.billing.selectors import (
    get_retryable_billing_record,
)

from apps.billing.invoices.services import (
    create_invoice,
    mark_invoice_paid,
    fail_invoice,
    expire_invoice,
)

logger = logging.getLogger(__name__)


# ==========================================
# CHECKOUT SESSION
# ==========================================
@transaction.atomic
def create_checkout_session(
    *,
    merchant,
    amount,
    currency,
    email,
    metadata=None,
):
    """
    Creates hosted checkout session
    """

    amount = Decimal(str(amount))

    invoice = create_invoice(
        merchant=merchant,
        amount=amount,
        currency=currency,
        email=email,
        provider_name="paystack",
        metadata=metadata,
    )

    logger.info(
        "Billing checkout session created",
        extra={
            "merchant_id": str(merchant.id),
            "invoice_id": str(invoice.id),
            "reference": (
                invoice.provider_reference
            ),
        },
    )

    return {
        "checkout_url": invoice.payment_link,
        "reference": (
            invoice.provider_reference
        ),
    }


# ==========================================
# PAYMENT WEBHOOK HANDLER
# ==========================================
@transaction.atomic
def handle_payment_webhook(
    *,
    provider_name,
    request,
    payload,
):
    """
    Handles provider payment webhooks safely
    """

    provider = get_provider(
        provider_name
    )

    # ==========================================
    # VERIFY WEBHOOK
    # ==========================================
    if not provider.verify_webhook(
        request
    ):

        logger.warning(
            "Invalid webhook signature",
            extra={
                "provider": provider_name,
            },
        )

        return

    # ==========================================
    # PARSE PAYLOAD
    # ==========================================
    parsed = provider.parse_webhook(
        payload
    )

    if parsed.get("status") == "ignored":
        return

    reference = parsed.get(
        "reference"
    )

    if not reference:

        logger.warning(
            "Webhook missing reference",
            extra={
                "provider": provider_name,
            },
        )

        return

    # ==========================================
    # LOCK INVOICE
    # ==========================================
    from apps.billing.invoices.selectors import (
        get_invoice_by_reference,
    )

    invoice = get_invoice_by_reference(
        reference
    )

    if not invoice:

        logger.warning(
            "Invoice not found",
            extra={
                "reference": reference,
            },
        )

        return

    # ==========================================
    # SUCCESS
    # ==========================================
    if parsed["status"] == "success":

        # Idempotency
        if invoice.status == BillingStatus.PAID:
            return

        mark_invoice_paid(invoice)

        # ------------------------
        # AUTO REACTIVATE
        # ------------------------
        from apps.billing.dunning.services import (
            reactivate_merchant,
        )

        reactivate_merchant(
            invoice.merchant
        )

        logger.info(
            "Billing payment successful",
            extra={
                "merchant_id": str(
                    invoice.merchant_id
                ),
                "reference": reference,
            },
        )

        return

    # ==========================================
    # FAILURE
    # ==========================================
    if parsed["status"] == "failed":

        fail_invoice(
            invoice=invoice,
            reason=parsed.get("reason"),
        )

        logger.warning(
            "Billing payment failed",
            extra={
                "merchant_id": str(
                    invoice.merchant_id
                ),
                "reference": reference,
                "reason": parsed.get(
                    "reason"
                ),
            },
        )


# ==========================================
# RETRY PAYMENT
# ==========================================
@transaction.atomic
def retry_payment(
    *,
    reference,
):
    """
    Creates retry payment session
    """

    record = (
        get_retryable_billing_record(
            reference
        )
    )

    if not record:

        raise ValueError(
            "Billing record not retryable"
        )

    # ==========================================
    # EXPIRE OLD INVOICE
    # ==========================================
    expire_invoice(record)

    # ==========================================
    # CREATE NEW INVOICE
    # ==========================================
    retry_invoice = create_invoice(
        merchant=record.merchant,
        amount=record.amount,
        currency=record.currency,
        email=record.email,
        provider_name=record.provider,
        metadata={
            "retry_of": str(record.id),
        },
    )

    retry_invoice.retry_count = (
        record.retry_count + 1
    )

    retry_invoice.last_retry_at = (
        record.updated_at
    )

    retry_invoice.save(
        update_fields=[
            "retry_count",
            "last_retry_at",
        ]
    )

    logger.info(
        "Billing retry session created",
        extra={
            "merchant_id": str(
                record.merchant_id
            ),
            "old_reference": reference,
            "new_reference": (
                retry_invoice.provider_reference
            ),
        },
    )

    return {
        "checkout_url": (
            retry_invoice.payment_link
        ),
        "reference": (
            retry_invoice.provider_reference
        ),
    }