# apps/recovery/policy/registry.py

from apps.recovery.policy.rules.base import PolicyRule

from apps.recovery.policy.rules.click_rules import (
    clicked_payment_link,
    clicked_payment_link_action,
)

from apps.recovery.policy.rules.failure_rules import (
    expired_card,
    expired_card_action,
    insufficient_funds,
    insufficient_funds_action,
)

from apps.recovery.policy.rules.attempt_rules import (
    late_stage_recovery,
    late_stage_recovery_action,
)

from apps.recovery.policy.rules.value_rules import (
    high_value_customer,
    high_value_customer_action,
)


FAILED_PAYMENT_RULES = [

    PolicyRule(
        name="clicked_payment_link",
        priority=100,
        condition=clicked_payment_link,
        action=clicked_payment_link_action,
    ),

    PolicyRule(
        name="expired_card",
        priority=90,
        condition=expired_card,
        action=expired_card_action,
    ),

    PolicyRule(
        name="late_stage_recovery",
        priority=80,
        condition=late_stage_recovery,
        action=late_stage_recovery_action,
    ),

    PolicyRule(
        name="high_value_customer",
        priority=70,
        condition=high_value_customer,
        action=high_value_customer_action,
    ),

    PolicyRule(
        name="insufficient_funds",
        priority=60,
        condition=insufficient_funds,
        action=insufficient_funds_action,
    ),
]