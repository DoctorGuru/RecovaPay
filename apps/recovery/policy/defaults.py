from datetime import timedelta

from apps.recovery.decisions import (
    RecoveryDecision,
)


def default_decision():

    return RecoveryDecision(
        should_retry=True,

        delay=timedelta(hours=6),

        channel="email",

        template="generic_v1",

        policy_name="default",

        reason_code="fallback",

        confidence=0.50,
    )