from datetime import timedelta
from django.utils import timezone
from django.db import transaction

from apps.recovery.models import RecoveryAttemptLog
from apps.orders.models import Order, AbandonedCheckout
from apps.analytics.services import log_recovery_event
from apps.messaging.tasks import send_recovery_message_task
from apps.recovery.guards import should_send_recovery
from apps.messaging.services import send_message
from apps.messaging.builders import build_recovery_message
from apps.messaging.services import select_best_channel, get_fallback_channels

from decimal import Decimal

def _make_json_safe(data):
    if isinstance(data, dict):
        return {k: _make_json_safe(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [_make_json_safe(v) for v in data]
    elif isinstance(data, Decimal):
        return float(data)  # or str(data)
    return data


# ---------------------------------------------------
# FLOW DEFINITIONS
# ---------------------------------------------------

RECOVERY_FLOWS = {
    "abandoned_cart": [
        {"delay": timedelta(minutes=10), "channel": "whatsapp"},
        {"delay": timedelta(hours=1), "channel": "sms"},
        {"delay": timedelta(hours=6), "channel": "email"},
    ],
    "failed_payment": [
        {"delay": timedelta(minutes=5), "channel": "whatsapp"},
        {"delay": timedelta(minutes=30), "channel": "sms"},
        {"delay": timedelta(hours=2), "channel": "email"},
    ],
}


# ---------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------

def schedule_recovery_flow(*, merchant, entity, entity_type, customer_identifier):
    """
    Idempotent scheduling
    """

    with transaction.atomic():
        existing = RecoveryAttemptLog.objects.select_for_update().filter(
            merchant=merchant,
            entity_id=str(entity.id),
            entity_type=entity_type,
        ).exists()

        if existing:
            return

        flow = RECOVERY_FLOWS.get(entity_type)
        if not flow:
            return

        now = timezone.now()

        attempts = [
            RecoveryAttemptLog(
                merchant=merchant,
                entity_type=entity_type,
                entity_id=str(entity.id),
                customer_identifier=customer_identifier,
                channel=step["channel"],
                attempt_number=idx,
                scheduled_at=now + step["delay"],
                status="scheduled",  # 🔥 NEW FIELD
            )
            for idx, step in enumerate(flow, start=1)
        ]

        RecoveryAttemptLog.objects.bulk_create(attempts)

    # enqueue OUTSIDE transaction (important)
    for attempt in attempts:
        send_recovery_message_task.apply_async(
            kwargs={"attempt_id": attempt.id},
            eta=attempt.scheduled_at,
        )


# ---------------------------------------------------
# EXECUTION (CELERY SAFE)
# ---------------------------------------------------

@transaction.atomic
def execute_recovery_attempt(*, attempt_id: int):
    """
    Fully idempotent + concurrency-safe execution
    """

    attempt = (
        RecoveryAttemptLog.objects
        .select_for_update()
        .filter(id=attempt_id)
        .first()
    )

    if not attempt:
        return

    # 🔥 HARD IDEMPOTENCY GUARD
    if attempt.status in ["sent", "delivered", "failed"]:
        return

    if not should_send_recovery(attempt=attempt):
        attempt.status = "cancelled"
        attempt.save(update_fields=["status"])
        return

    entity = _get_entity(attempt)
    if not entity:
        attempt.status = "failed"
        attempt.save(update_fields=["status"])
        return

    attempt.status = "processing"
    attempt.save(update_fields=["status"])

    message = build_recovery_message(
        attempt=attempt,
        entity=entity,
    )

    primary_channel = select_best_channel(
        merchant=attempt.merchant,
        entity_type=attempt.entity_type,
        fallback=attempt.channel,
    )

    channels_to_try = [primary_channel] + get_fallback_channels(primary_channel)

    delivered = False
    final_response = {}
    total_cost = 0

    for channel in channels_to_try:
        try:
            response = send_message(
                channel=channel,
                recipient=attempt.customer_identifier,
                message=message,
            )

            delivered = response.get("delivered", False)
            cost = response.get("cost", 0)
            total_cost += cost

            log_recovery_event(
                merchant=attempt.merchant,
                entity_type=attempt.entity_type,
                entity_id=attempt.entity_id,
                channel=channel,
                occurred_at=timezone.now(),
                delivered=delivered,
                message_cost=cost,
            )

            final_response = response

            if delivered:
                break

        except Exception as e:
            # 🔥 log error properly (Sentry/Datadog hook goes here)
            final_response = {"error": str(e)}
            continue

    # ---------------------------------------------------
    # FINAL STATE UPDATE
    # ---------------------------------------------------

    attempt.sent_at = timezone.now()
    attempt.provider_response = _make_json_safe(final_response)
    attempt.cost = total_cost  # 🔥 NEW FIELD

    if delivered:
        attempt.status = "delivered"
        attempt.delivered = True
    else:
        attempt.status = "failed"
        attempt.delivered = False

    attempt.save(
        update_fields=[
            "status",
            "delivered",
            "sent_at",
            "provider_response",
            "cost",
        ]
    )


# ---------------------------------------------------
# ENTITY RESOLUTION
# ---------------------------------------------------

def _get_entity(attempt):
    model_map = {
        "abandoned_cart": AbandonedCheckout,
        "failed_payment": Order,
    }

    model = model_map.get(attempt.entity_type)
    if not model:
        return None

    return model.objects.filter(id=attempt.entity_id).first()


# ---------------------------------------------------
# CANCELLATION
# ---------------------------------------------------

def cancel_recovery_for_entity(*, entity_id, merchant_id):
    """
    Soft cancel future attempts
    """

    RecoveryAttemptLog.objects.filter(
        merchant_id=merchant_id,
        entity_id=str(entity_id),
        status__in=["scheduled", "processing"],
    ).update(status="cancelled")