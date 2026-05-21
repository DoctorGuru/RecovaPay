from .base import BaseEvent


class PaymentFailedEventV1(BaseEvent):
    event_type = "payment.failed.v1"

    @classmethod
    def build(
        cls,
        *,
        merchant_id: int,
        order_id: str,
        amount: float,
        currency: str,
        failure_reason: str,
        email: str | None = None,
        phone: str | None = None,
    ):
        return {
            "event_type": cls.event_type,
            "payload": {
                "merchant_id": merchant_id,
                "order_id": order_id,
                "amount": amount,
                "currency": currency,
                "failure_reason": failure_reason,
                "email": email,
                "phone": phone,
            },
        }