from .base import BaseEvent


class RecoverySucceededEventV1(BaseEvent):
    event_type = "recovery.succeeded.v1"

    @classmethod
    def build(
        cls,
        *,
        merchant_id: int,
        recovery_id: int,
        amount: float,
    ):
        return {
            "event_type": cls.event_type,
            "payload": {
                "merchant_id": merchant_id,
                "recovery_id": recovery_id,
                "amount": amount,
            },
        }