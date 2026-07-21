from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True, frozen=True)
class CheckoutSession:
    """
    Hosted checkout/subscription approval session.
    """

    checkout_url: str
    reference: str


@dataclass(slots=True, frozen=True)
class ProviderSubscription:
    """
    Result returned after creating a subscription with a
    billing provider.
    """

    subscription_id: str
    approval_url: str
    status: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class PaymentVerification:
    """
    Normalized payment/subscription verification result.

    Every billing provider converts its response into this
    object so the billing domain remains provider-agnostic.
    """

    success: bool

    transaction_id: str

    reference: str

    subscription_id: str = ""

    customer_id: str = ""

    current_period_end: datetime | None = None

    payload: dict[str, Any] = field(default_factory=dict)