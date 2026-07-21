
import logging

from apps.recovery.contexts import RecoveryContext
from apps.recovery.decisions import RecoveryDecision
from apps.recovery.policy.defaults import (
    default_decision,
)


logger = logging.getLogger(__name__)


class PolicyEngine:
    """
    Evaluates policy rules in priority order.

    First matching rule wins.
    """

    def __init__(self, rules):
        self.rules = sorted(
            rules,
            key=lambda rule: rule.priority,
            reverse=True,
        )

    def evaluate(
        self,
        context: RecoveryContext,
    ) -> RecoveryDecision:

        for rule in self.rules:
            try:

                if rule.condition(context):

                    decision = rule.action(context)

                    logger.info(
                        "policy_rule_matched",
                        extra={
                            "rule": rule.name,
                            "recovery_id": context.recovery_id,
                            "merchant_id": context.merchant_id,
                        },
                    )

                    return decision

            except Exception:

                logger.exception(
                    "policy_rule_failed",
                    extra={
                        "rule": rule.name,
                        "recovery_id": context.recovery_id,
                    },
                )

        return default_decision()