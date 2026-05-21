from shared.event_registry import register
from apps.analytics.ingestion import record_metric


@register("recovery.created.v1")
def handle_recovery_created(event: dict):
    payload = event["payload"]

    record_metric(
        merchant_id=payload["merchant_id"],
        recovery_id=payload["recovery_id"],
        event_type="recovery.created",
        failure_reason=payload.get("failure_reason"),
        metadata={
            "source": "system",
        },
    )


@register("recovery.attempted.v1")
def handle_recovery_attempted(event: dict):
    payload = event["payload"]

    record_metric(
        merchant_id=payload["merchant_id"],
        recovery_id=payload["recovery_id"],
        event_type="recovery.attempted",
        channel=payload.get("channel"),
        metadata={
            "attempt": payload.get("attempt"),
            "template": payload.get("template"),
        },
    )


@register("recovery.succeeded.v1")
def handle_recovery_succeeded(event: dict):
    payload = event["payload"]

    record_metric(
        merchant_id=payload["merchant_id"],
        recovery_id=payload["recovery_id"],
        event_type="recovery.succeeded",
        amount=payload.get("amount"),
        metadata={
            "attribution": "system",
        },
    )