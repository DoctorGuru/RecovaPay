# apps/recovery/policy/rules/failure_rules.py

from datetime import timedelta

from apps.recovery.decisions import RecoveryDecision


def expired_card(context):
    return context.failure_reason == "expired_card"


def expired_card_action(context):

    return RecoveryDecision(
        should_retry=False,

        delay=timedelta(),

        channel="email",

        template="expired_card_v1",

        policy_name="expired_card",

        reason_code="hard_decline",

        confidence=0.99,
    )


def insufficient_funds(context):
    return context.failure_reason == "insufficient_funds"


def insufficient_funds_action(context):

    return RecoveryDecision(
        should_retry=True,

        delay=timedelta(hours=24),

        channel=None,
        template=None,

        policy_name="insufficient_funds",

        reason_code="soft_decline",

        confidence=0.80,
    )