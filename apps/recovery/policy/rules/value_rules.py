# apps/recovery/policy/rules/value_rules.py

from datetime import timedelta

from apps.recovery.decisions import RecoveryDecision


def high_value_customer(context):
    return context.is_high_value


def high_value_customer_action(context):

    preferred_channel = (
        "whatsapp"
        if context.has_phone
        else "email"
    )

    return RecoveryDecision(
        should_retry=True,

        delay=timedelta(hours=4),

        channel=preferred_channel,

        template="high_value_v1",

        policy_name="high_value_customer",

        reason_code="revenue_priority",

        confidence=0.75,
    )