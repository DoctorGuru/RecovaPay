from typing import Optional

from apps.recovery.models import Recovery, RecoveryStatus
from apps.recovery.services import mark_recovered


ACTIVE_STATUSES = ["pending", "active"]


def _find_recovery(store, order_id: Optional[str]) -> Optional[Recovery]:
    if not order_id:
        return None

    return (
        Recovery.objects
        .filter(
            merchant_id=store.merchant_id,
            order_id=order_id,
            status__in=ACTIVE_STATUSES,
        )
        .order_by("-created_at")
        .first()
    )


def handle_order_paid(*, store, data: dict) -> None:
    """
    Reconcile when Shopify confirms an order is paid.
    This is the SOURCE OF TRUTH even if payment webhook was missed.
    """

    order_id = str(data.get("id"))
    amount = data.get("total_price") or data.get("current_total_price")

    recovery = _find_recovery(store, order_id)
    if not recovery:
        return

    # Idempotency guard
    if recovery.status == RecoveryStatus.RECOVERED:
        return

    mark_recovered(
        recovery=recovery,
        amount=amount,
    )


def handle_order_cancelled(*, store, data: dict) -> None:
    """
    If order is cancelled, stop recovery attempts.
    """

    order_id = str(data.get("id"))

    recovery = _find_recovery(store, order_id)
    if not recovery:
        return

    if recovery.status in [RecoveryStatus.RECOVERED, RecoveryStatus.FAILED]:
        return

    recovery.status = RecoveryStatus.FAILED
    recovery.save(update_fields=["status"])


def handle_order_refunded(*, store, data: dict) -> None:
    """
    Optional: if refunded after recovery, you may want to track reversal.
    For now: no-op or mark for analytics extension.
    """

    # Intentionally minimal—extend later for revenue reversal tracking
    return