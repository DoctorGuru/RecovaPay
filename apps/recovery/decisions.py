
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Dict, Optional


@dataclass(slots=True)
class RecoveryDecision:
    """
    Final decision produced by the intelligence layer.
    """

    should_retry: bool

    delay: timedelta

    channel: Optional[str] = None
    template: Optional[str] = None

    reason_code: str = "unknown"
    policy_name: str = "default"

    confidence: float = 0.0

    metadata: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "should_retry": self.should_retry,
            "delay_seconds": int(self.delay.total_seconds()),
            "channel": self.channel,
            "template": self.template,
            "reason_code": self.reason_code,
            "policy_name": self.policy_name,
            "confidence": self.confidence,
            "metadata": self.metadata,
        }