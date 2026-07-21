
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Dict, List, Optional


@dataclass(slots=True)
class RecoveryStep:
    """
    A single execution step.
    """

    action: str

    channel: Optional[str] = None
    template: Optional[str] = None

    delay: timedelta = timedelta(0)

    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RecoveryPlan:
    """
    Multi-step recovery workflow.
    """

    name: str

    steps: List[RecoveryStep] = field(default_factory=list)

    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_step(self, step: RecoveryStep):
        self.steps.append(step)