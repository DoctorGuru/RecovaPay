import logging
from django.db import transaction, IntegrityError

from apps.payments.models import Payment, PaymentStatus
from apps.recovery.models import Recovery
from apps.recovery.services import create_recovery, mark_recovered


logger = logging.getLogger(__name__)


@transaction.atomic
def handle_failed_payment(*, event, merchant):
    """
    Canonical entry point for failed payments.

    Responsibilities:
    - enforce idempotency (DB-level)
    - create/update payment
    - trigger recovery ONLY once
    """

    try:
        payment, created = Payment.objects.get_or_create(
            external_id=event.external_id,
            source=event.source_name,
            defaults={
                "merchant": merchant,
                "order_id": event.order_id,
                "amount": event.amount,
                "currency": event.currency,
                "status": PaymentStatus.FAILED,
                "email": event.email,
                "phone": event.phone,
                "metadata": {
                    "raw_reason": event.raw_failure_reason,
                },
            },
        )

    except IntegrityError:
        # Race condition fallback (another worker created it)
        payment = Payment.objects.select_for_update().get(
            external_id=event.external_id,
            source=event.source_name,
        )
        created = False

    # ------------------------
    # EXISTING PAYMENT LOGIC
    # ------------------------
    if not created:
        updated_fields = []

        # If payment was previously succeeded → ignore
        if payment.status == PaymentStatus.SUCCEEDED:
            logger.info(
                "payment.failed.ignored_already_succeeded",
                extra={
                    "payment_id": payment.id,
                    "external_id": event.external_id,
                },
            )
            return payment

        # Update missing fields (data enrichment)
        if not payment.email and event.email:
            payment.email = event.email
            updated_fields.append("email")

        if not payment.phone and event.phone:
            payment.phone = event.phone
            updated_fields.append("phone")

        # Update metadata safely
        metadata = payment.metadata or {}
        metadata["raw_reason"] = event.raw_failure_reason
        payment.metadata = metadata
        updated_fields.append("metadata")

        if updated_fields:
            payment.save(update_fields=updated_fields)

        logger.info(
            "payment.failed.duplicate",
            extra={
                "payment_id": payment.id,
                "external_id": event.external_id,
            },
        )

        return payment

    # ------------------------
    # NEW PAYMENT → TRIGGER RECOVERY
    # ------------------------
    create_recovery(
        merchant_id=merchant.id,
        order_id=event.order_id,
        amount=event.amount,
        currency=event.currency,
        failure_reason=event.failure_reason,
        external_payment_id=event.external_id,
        email=event.email,
        phone=event.phone,
        metadata={
            "source_type": event.source_type,
            "source_name": event.source_name,
            "raw_reason": event.raw_failure_reason,
        },
    )

    logger.info(
        "payment.failed.created",
        extra={
            "payment_id": payment.id,
            "merchant_id": str(merchant.id),
            "external_id": event.external_id,
        },
    )

    return payment


@transaction.atomic
def handle_payment_success(*, event, merchant):
    """
    Handles successful payment and closes recovery loop
    """

    try:
        payment = Payment.objects.select_for_update().get(
            external_id=event.external_id,
            source=event.source_name,
        )
    except Payment.DoesNotExist:
        # Payment not tracked → ignore safely
        return None

    # Already succeeded → idempotent
    if payment.status == PaymentStatus.SUCCEEDED:
        return payment

    payment.status = PaymentStatus.SUCCEEDED
    payment.save(update_fields=["status"])

    # ------------------------
    # FIND ACTIVE RECOVERY
    # ------------------------
    recovery = Recovery.objects.filter(
        external_payment_id=event.external_id,
        merchant_id=merchant.id,
        status__in=["pending", "active"],
    ).first()

    if not recovery:
        return payment

    # ------------------------
    # MARK RECOVERED
    # ------------------------
    mark_recovered(
        recovery=recovery,
        amount=event.amount,
    )

    return payment