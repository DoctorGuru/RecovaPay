from shared.event_registry import register
from apps.recovery.services import create_recovery


@register("payment.failed.v1")
def handle_payment_failed(event):
    payload = event["payload"]

    create_recovery(
        merchant_id=payload["merchant_id"],
        order_id=payload["order_id"],
        amount=payload["amount"],
        currency=payload["currency"],

        source_name=payload.get("source_name","unknown",),
        email=payload.get("email"),
        phone=payload.get("phone"),
        
        failure_reason=payload["failure_reason"],
        metadata={"source": "event"},
    )