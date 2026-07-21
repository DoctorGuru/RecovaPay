# apps/recovery/policy/rules/click_rules.py

from datetime import timedelta

from apps.recovery.decisions import RecoveryDecision


def clicked_payment_link(context):
    return context.has_click


def clicked_payment_link_action(context):

    return RecoveryDecision(
        should_retry=True,

        delay=timedelta(hours=2),

        channel="whatsapp"
        if context.has_phone
        else "email",

        template="urgent_retry_v1",

        policy_name="clicked_payment_link",

        reason_code="engaged_customer",

        confidence=0.95,
    )