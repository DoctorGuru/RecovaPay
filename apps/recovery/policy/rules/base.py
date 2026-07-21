# apps/recovery/policy/rules/base.py

from dataclasses import dataclass
from typing import Callable

from apps.recovery.contexts import RecoveryContext
from apps.recovery.decisions import RecoveryDecision


@dataclass(slots=True)
class PolicyRule:
    """
    condition -> action
    """

    name: str

    priority: int

    condition: Callable[[RecoveryContext], bool]

    action: Callable[[RecoveryContext], RecoveryDecision]