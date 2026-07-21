from apps.recovery.links.models import RecoveryLink
from apps.payments.models import Payment
from apps.recovery.models import Recovery

from django.db.models import Count



def get_link_stats(recovery_id: int):
    """
    Aggregate recovery link engagement statistics.
    """

    links = RecoveryLink.objects.filter(
        recovery_id=recovery_id
    ).annotate(
        calculate_count=Count("clicks")
    )

    total_clicks = sum(
        link.calculate_count for link in links
    )

    return {
        "total_links": links.count(),
        "total_clicks": total_clicks,
    }


def get_contact_channels(order_id: str):
    """
    Determine available communication channels
    for a recovery flow based on payment data.
    """

    payment = (
        Payment.objects
        .filter(order_id=order_id)
        .order_by("-created_at")
        .first()
    )

    if not payment:
        return {
            "has_email": False,
            "has_phone": False,
            "email": None,
            "phone": None,
        }

    return {
        "has_email": bool(payment.email),
        "has_phone": bool(payment.phone),
        "email": payment.email,
        "phone": payment.phone,
    }


def get_active_recovery(
    *,
    external_payment_id,
    merchant_id,
):
    return (
        Recovery.objects.filter(
            external_payment_id=external_payment_id,
            merchant_id=merchant_id,
            status__in=[
                "pending",
                "active",
            ],
        )
        .first()
    )