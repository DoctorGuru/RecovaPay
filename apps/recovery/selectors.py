from apps.recovery.links.models import RecoveryLink
from apps.payments.models import Payment


def get_link_stats(recovery_id: int):
    """
    Aggregate recovery link engagement statistics.
    """

    links = RecoveryLink.objects.filter(
        recovery_id=recovery_id
    )

    total_clicks = sum(link.clicks for link in links)

    return {
        "clicks": total_clicks,
        "has_click": total_clicks > 0,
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