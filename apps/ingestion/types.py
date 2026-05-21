from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class PaymentFailureEvent:
    external_id: str
    order_id: str

    amount: Decimal
    currency: str

    email: Optional[str]
    phone: Optional[str]

    failure_reason: str
    raw_failure_reason: str

    source_type: str
    source_name: str

    raw_payload: dict


@dataclass
class PaymentSuccessEvent:
    external_id: str
    order_id: str

    amount: Decimal
    currency: str

    email: Optional[str]
    phone: Optional[str]

    source_type: str
    source_name: str

    raw_payload: dict