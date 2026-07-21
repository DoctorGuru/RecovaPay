# apps/recovery/policy/rules/attempt_rules.py

from datetime import timedelta

from apps.recovery.decisions import (
    RecoveryDecision,
)


def late_stage_recovery(context):
    """
    Customer has already ignored
    several recovery attempts.
    """

    return context.attempt_count >= 3


def late_stage_recovery_action(context):

    preferred_channel = (
        "whatsapp"
        if context.has_phone
        else "email"
    )

    return RecoveryDecision(
        should_retry=True,

        delay=timedelta(hours=48),

        channel=preferred_channel,

        template="last_chance_v1",

        policy_name="late_stage_recovery",

        reason_code="attempt_exhaustion",

        confidence=0.90,
    )