from django.db.models import QuerySet

from apps.billing.models import (
    PaymentAttempt,
    PaymentStatus,
)


# ==========================================================
# BASE QUERYSET
# ==========================================================

PAYMENT_QS = (
    PaymentAttempt.objects
    .select_related(
        "invoice",
        "invoice__merchant",
        "invoice__subscription",
        "invoice__subscription__plan",
    )
)


# ==========================================================
# SINGLE PAYMENT
# ==========================================================

def get_payment(
    payment_id,
) -> PaymentAttempt | None:
    """
    Returns a payment attempt by ID.
    """

    return PAYMENT_QS.filter(
        id=payment_id,
    ).first()

def get_payment_for_merchant(
    payment_id,
    merchant,
) -> PaymentAttempt | None:
    """
    Returns a payment attempt belonging to a merchant.
    """

    return PAYMENT_QS.filter(
        id=payment_id,
        invoice__merchant=merchant,
    ).first()

def get_payment_by_reference(
    provider_reference,
) -> PaymentAttempt | None:
    """
    Returns a payment attempt using the provider reference.
    """

    return PAYMENT_QS.filter(
        provider_reference=provider_reference,
    ).first()


def get_latest_payment(
    invoice,
) -> PaymentAttempt | None:
    """
    Returns the latest payment attempt for an invoice.
    """

    return (
        PAYMENT_QS.filter(
            invoice=invoice,
        )
        .order_by("-attempted_at")
        .first()
    )


def get_latest_successful_payment(
    invoice,
) -> PaymentAttempt | None:
    """
    Returns the latest successful payment.
    """

    return (
        PAYMENT_QS.filter(
            invoice=invoice,
            status=PaymentStatus.SUCCESS,
        )
        .order_by("-completed_at")
        .first()
    )


# ==========================================================
# COLLECTIONS
# ==========================================================

def get_invoice_payments(
    invoice,
) -> QuerySet[PaymentAttempt]:
    """
    Returns all payment attempts for an invoice.
    """

    return (
        PAYMENT_QS.filter(
            invoice=invoice,
        )
        .order_by("-attempted_at")
    )


def get_merchant_payments(
    merchant,
) -> QuerySet[PaymentAttempt]:
    """
    Returns all payment attempts belonging to a merchant.
    """

    return (
        PAYMENT_QS.filter(
            invoice__merchant=merchant,
        )
        .order_by("-attempted_at")
    )


def get_pending_payments() -> QuerySet[PaymentAttempt]:
    """
    Returns pending payment attempts.
    """

    return (
        PAYMENT_QS.filter(
            status=PaymentStatus.PENDING,
        )
        .order_by("attempted_at")
    )


def get_failed_payments() -> QuerySet[PaymentAttempt]:
    """
    Returns failed payment attempts.
    """

    return (
        PAYMENT_QS.filter(
            status=PaymentStatus.FAILED,
        )
        .order_by("-attempted_at")
    )


def get_successful_payments() -> QuerySet[PaymentAttempt]:
    """
    Returns successful payment attempts.
    """

    return (
        PAYMENT_QS.filter(
            status=PaymentStatus.SUCCESS,
        )
        .order_by("-completed_at")
    )