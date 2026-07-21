from typing import Optional

from apps.recovery.models import (
    Recovery,
    RecoveryStatus,
)
from apps.recovery.services import mark_recovered


ACTIVE_RECOVERY_STATUSES = [
    RecoveryStatus.PENDING,
    RecoveryStatus.ACTIVE,
]


def _find_recovery(
    *,
    merchant_id,
    order_id: Optional[str],
) -> Optional[Recovery]:
    """
    Find the most recent active recovery for an order.
    """

    if not order_id:
        return None

    return (
        Recovery.objects.filter(
            merchant_id=merchant_id,
            order_id=order_id,
            status__in=ACTIVE_RECOVERY_STATUSES,
        )
        .order_by("-created_at")
        .first()
    )


def _extract_order_amount(data: dict):
    """
    Shopify amount extraction helper.
    """

    return (
        data.get("current_total_price")
        or data.get("total_price")
        or data.get("amount")
    )


def handle_order_paid(*, store, data: dict) -> None:
    """
    Shopify orders/paid webhook.

    Acts as the source of truth for payment completion.
    Used as a safety net if payment success webhooks
    were delayed or missed.
    """

    order_id = str(data.get("id"))

    recovery = _find_recovery(
        merchant_id=store.merchant_id,
        order_id=order_id,
    )

    if not recovery:
        return

    if recovery.status == RecoveryStatus.RECOVERED:
        return

    amount = (
        _extract_order_amount(data)
        or recovery.amount
    )

    mark_recovered(
        recovery=recovery,
        amount=amount,
    )


def handle_order_cancelled(*, store, data: dict) -> None:
    """
    Shopify orders/cancelled webhook.

    Stop further recovery attempts because
    the order is no longer recoverable.
    """

    order_id = str(data.get("id"))

    recovery = _find_recovery(
        merchant_id=store.merchant_id,
        order_id=order_id,
    )

    if not recovery:
        return

    if recovery.status in (
        RecoveryStatus.RECOVERED,
        RecoveryStatus.FAILED,
    ):
        return

    recovery.status = RecoveryStatus.FAILED

    recovery.save(
        update_fields=["status"],
    )


def handle_order_refunded(*, store, data: dict) -> None:
    """
    Shopify orders/refunded webhook.

    Reserved for future revenue reversal
    analytics and reporting.
    """

    return None