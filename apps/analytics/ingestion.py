from typing import Optional, Dict, Any

from django.db import transaction

from apps.analytics.models import RecoveryMetric


def _build_dedupe_key(
    *,
    merchant_id: int,
    recovery_id: int,
    event_type: str,
    metadata: Optional[Dict[str, Any]],
) -> str:
    """
    Creates a deterministic key to prevent duplicate metric rows.

    We use:
    - event_type
    - recovery_id
    - attempt (if present)
    """

    attempt = None
    if metadata:
        attempt = metadata.get("attempt")

    return f"{merchant_id}:{recovery_id}:{event_type}:{attempt}"


@transaction.atomic
def record_metric(
    *,
    merchant_id: int,
    recovery_id: int,
    event_type: str,
    amount: Optional[float] = None,
    channel: Optional[str] = None,
    failure_reason: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
):
    """
    Central analytics ingestion point.

    Guarantees:
    - idempotency (via metadata dedupe)
    - consistency across all events
    """

    metadata = metadata or {}

    dedupe_key = _build_dedupe_key(
        merchant_id=merchant_id,
        recovery_id=recovery_id,
        event_type=event_type,
        metadata=metadata,
    )

    # Prevent duplicate insert (idempotency)
    exists = RecoveryMetric.objects.filter(
        merchant_id=merchant_id,
        recovery_id=recovery_id,
        event_type=event_type,
        metadata__dedupe_key=dedupe_key,
    ).exists()

    if exists:
        return

    # Attach dedupe key into metadata
    metadata["dedupe_key"] = dedupe_key

    RecoveryMetric.objects.create(
        merchant_id=merchant_id,
        recovery_id=recovery_id,
        event_type=event_type,
        amount=amount,
        channel=channel,
        failure_reason=failure_reason,
        metadata=metadata,
    )