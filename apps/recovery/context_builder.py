
from apps.recovery.contexts import RecoveryContext
from apps.recovery.selectors import (
    get_contact_channels,
    get_link_stats,
)


def build_recovery_context(recovery):
    """
    Convert Recovery ORM model
    into RecoveryContext.
    """

    stats = get_link_stats(recovery.id) or {}
    contacts = get_contact_channels(recovery.order_id) or {}

    return RecoveryContext(
        recovery_id=str(recovery.id),
        merchant_id=str(recovery.merchant_id),
        source_name=getattr(recovery,"source_name","unknown",),

        customer_id=str(recovery.customer_id)
        if getattr(recovery, "customer_id", None)
        else None,

        email=getattr(recovery, "email", None),
        phone=getattr(recovery, "phone", None),

        amount=recovery.amount,
        currency=recovery.currency,

        failure_reason=recovery.failure_reason or "",
        attempt_count=recovery.attempt_count or 0,

        has_click=bool(stats.get("has_click")),
        has_opened=bool(stats.get("has_open")),

        timezone=getattr(
            recovery.merchant,
            "timezone",
            "UTC",
        ),

        merchant_timezone=getattr(
            recovery.merchant,
            "timezone",
            "UTC",
        ),
        merchant_segment=getattr(
            recovery.merchant,
            "segment",
            None,
        ),
        customer_country=getattr(
            recovery,
            "customer_country",
            None,
        ),

        subscription_age_days=getattr(
            recovery,
            "subscription_age_days",
            None,
        ),

        metadata={
            "contact_channels": contacts,
            "link_stats": stats,
            "order_id": str(recovery.order_id)
            if getattr(recovery, "order_id", None)
            else None,
        },
    )