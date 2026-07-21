from apps.recovery.context_builder import (
    build_recovery_context,
)

from apps.recovery.policy.engine import (
    PolicyEngine,
)

from apps.recovery.policy.registry import (
    FAILED_PAYMENT_RULES,
)

from apps.recovery.bandit import (
    choose_channel_bandit,
    choose_template_bandit,
)


def build_recovery_decision(recovery):
    """
    Central intelligence entrypoint.

    Policy engine determines
    retry behavior.

    Bandits optimize
    channel/template.
    """

    context = build_recovery_context(
        recovery
    )

    engine = PolicyEngine(
        FAILED_PAYMENT_RULES
    )

    decision = engine.evaluate(
        context
    )

    if not decision.should_retry:
        return decision

    available_channels = []

    if context.has_phone:
        available_channels.append(
            "whatsapp"
        )

    if context.has_email:
        available_channels.append(
            "email"
        )

    if (
        decision.channel is None
        and available_channels
    ):
        decision.channel = (
            choose_channel_bandit(
                merchant=recovery.merchant,
                candidates=available_channels,
            )
        )

    if decision.template is None:

        candidates = [
            "generic_v1",
            "generic_v2",
        ]

        decision.template = (
            choose_template_bandit(
                merchant=recovery.merchant,
                recovery_id=recovery.id,
                candidates=candidates,
            )
        )

    return decision