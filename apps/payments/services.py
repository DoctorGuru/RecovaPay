import logging

from django.db import (
    transaction,
    IntegrityError,
)

from apps.payments.models import (
    Payment,
    PaymentStatus,
)

from apps.recovery.models import (
    Recovery,
    RecoveryStatus,
)

from apps.recovery.services import (
    create_recovery,
    mark_recovered,
)

logger = logging.getLogger(__name__)


@transaction.atomic
def handle_failed_payment(
    *,
    event,
    merchant,
):
    """
    Canonical failed-payment entry point.

    Responsibilities:
    - payment idempotency
    - recovery creation
    - enrichment
    """

    try:

        payment, created = (
            Payment.objects.get_or_create(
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
                        "raw_reason": (
                            event.raw_failure_reason
                        ),
                    },
                },
            )
        )

    except IntegrityError:

        payment = (
            Payment.objects
            .select_for_update()
            .get(
                external_id=event.external_id,
                source=event.source_name,
            )
        )

        created = False

    # ---------------------------------
    # EXISTING PAYMENT
    # ---------------------------------

    if not created:

        if payment.status == PaymentStatus.SUCCEEDED:

            logger.info(
                "payment.failed.ignored_already_succeeded",
                extra={
                    "payment_id": payment.id,
                    "external_id": event.external_id,
                },
            )

            return payment

        updated_fields = []

        if not payment.email and event.email:
            payment.email = event.email
            updated_fields.append("email")

        if not payment.phone and event.phone:
            payment.phone = event.phone
            updated_fields.append("phone")

        metadata = payment.metadata or {}

        metadata["raw_reason"] = (
            event.raw_failure_reason
        )

        payment.metadata = metadata

        updated_fields.append("metadata")

        if updated_fields:

            payment.save(
                update_fields=updated_fields
            )

        logger.info(
            "payment.failed.duplicate",
            extra={
                "payment_id": payment.id,
                "merchant_id": str(
                    merchant.id
                ),
                "external_id": event.external_id,
                "source": event.source_name,
            },
        )

        return payment

    # ---------------------------------
    # CREATE RECOVERY
    # ---------------------------------

    recovery_exists = (
        Recovery.objects.filter(
            external_payment_id=event.external_id
        )
        .exists()
    )

    if not recovery_exists:

        create_recovery(
            merchant_id=merchant.id,
            source_name=event.source_name,
            order_id=event.order_id,
            amount=event.amount,
            currency=event.currency,
            failure_reason=event.failure_reason,
            external_payment_id=event.external_id,
            email=event.email,
            phone=event.phone,
            metadata={
                "source_type": (
                    event.source_type
                ),
                "source_name": (
                    event.source_name
                ),
                "raw_reason": (
                    event.raw_failure_reason
                ),
            },
        )

    logger.info(
        "payment.failed.created",
        extra={
            "merchant_id": str(
                merchant.id
            ),
            "external_id": event.external_id,
            "source": event.source_name,
            "amount": str(event.amount),
        },
    )

    return payment


@transaction.atomic
def handle_payment_success(
    *,
    event,
    merchant,
):
    """
    Handles successful payment
    and closes recovery loop.

    Supports recovery reconciliation even if the
    recovery had already exhausted attempts and
    moved to FAILED.
    """

    try:

        payment = (
            Payment.objects
            .select_for_update()
            .get(
                external_id=event.external_id,
                source=event.source_name,
            )
        )

    except Payment.DoesNotExist:

        logger.warning(
            "payment.success.payment_not_found",
            extra={
                "merchant_id": str(merchant.id),
                "external_id": event.external_id,
            },
        )

        return None

    if payment.status == PaymentStatus.SUCCEEDED:

        logger.info(
            "payment.success.already_processed",
            extra={
                "payment_id": payment.id,
            },
        )

    else:

        payment.status = PaymentStatus.SUCCEEDED

        payment.save(
            update_fields=[
                "status",
            ]
        )


    # ---------------------------------
    # FIND RECOVERY
    # ---------------------------------

    recovery = (
        Recovery.objects
        .filter(
            external_payment_id=event.external_id,
            merchant_id=merchant.id,
        )
        .exclude(
            status=RecoveryStatus.RECOVERED,
        )
        .order_by("-created_at")
        .first()
    )

    if not recovery:

        logger.info(
            "payment.success.no_recovery_found",
            extra={
                "merchant_id": str(merchant.id),
                "external_id": event.external_id,
            },
        )

        return payment

    # ---------------------------------
    # MARK RECOVERED
    # ---------------------------------

    mark_recovered(
        recovery=recovery,
        amount=event.amount,
    )

    logger.info(
        "payment.success.recovered",
        extra={
            "merchant_id": str(
                merchant.id
            ),
            "recovery_id": str(
                recovery.id
            ),
            "external_id": event.external_id,
        },
    )

    return payment