from django.utils import timezone
from decimal import Decimal

from .constants import RecoveryStatus
from apps.analytics.services import mark_entity_recovered


def mark_order_recovered(*, order, amount, entity_type, recovered_via=None):
    """
    Marks order as recovered AND syncs with analytics + billing.

    This ensures:
    - Attribution logic is respected
    - Billing is triggered
    - Order state is consistent
    """

    # -------------------------------------------------
    # 1️⃣ Analytics + billing (SOURCE OF TRUTH)
    # -------------------------------------------------
    event = mark_entity_recovered(
        entity=order,
        amount=Decimal(amount),
        entity_type=entity_type,
    )

    # If no attribution found → do NOT mark as recovered
    if not event:
        return None

    # -------------------------------------------------
    # 2️⃣ Update order state (DERIVED STATE)
    # -------------------------------------------------
    if order.recovery_status == RecoveryStatus.RECOVERED:
        return order  # idempotent

    order.recovery_status = RecoveryStatus.RECOVERED
    order.recovered_at = timezone.now()
    order.recovered_amount = amount
    order.recovered_via = recovered_via or event.channel

    order.save(
        update_fields=[
            "recovery_status",
            "recovered_at",
            "recovered_amount",
            "recovered_via",
            "updated_at",
        ]
    )

    return order


def mark_order_lost(order):
    """
    Marks order as lost (no recovery happened within window).
    """

    if order.recovery_status == RecoveryStatus.LOST:
        return order

    order.recovery_status = RecoveryStatus.LOST
    order.save(update_fields=["recovery_status", "updated_at"])

    return order