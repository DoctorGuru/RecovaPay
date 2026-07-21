from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional


@dataclass(slots=True)
class RecoveryContext:
    """
    Canonical intelligence input.
    """

    # ------------------------
    # REQUIRED FIELDS (NO DEFAULTS)
    # ------------------------
    recovery_id: str
    merchant_id: str
    amount: Decimal
    currency: str
    failure_reason: str
    attempt_count: int

    # ------------------------
    # OPTIONAL CORE IDENTITY
    # ------------------------
    customer_id: Optional[str] = None

    # ------------------------
    # CONTACTS
    # ------------------------
    email: Optional[str] = None
    phone: Optional[str] = None

    # ------------------------
    # MERCHANT INFO
    # ------------------------
    merchant_timezone: str = "UTC"
    timezone: str = "UTC"
    merchant_segment: Optional[str] = None

    # ------------------------
    # ENGAGEMENT SIGNALS
    # ------------------------
    has_click: bool = False
    has_opened: bool = False

    # ------------------------
    # PLATFORM
    # ------------------------
    source_name: str = "unknown"

    # ------------------------
    # ENRICHMENT
    # ------------------------
    customer_country: Optional[str] = None
    subscription_age_days: Optional[int] = None

    # ------------------------
    # EXTENSIBILITY
    # ------------------------
    metadata: Dict[str, Any] = field(default_factory=dict)

    # ------------------------
    # DERIVED FEATURES
    # ------------------------
    @property
    def is_high_value(self) -> bool:
        return self.amount >= Decimal("100.00")

    @property
    def has_email(self) -> bool:
        return bool(self.email)

    @property
    def has_phone(self) -> bool:
        return bool(self.phone)