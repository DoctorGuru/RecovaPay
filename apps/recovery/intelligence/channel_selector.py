
from decimal import Decimal

from apps.analytics.selectors_performance import (
    get_channel_success_rate,
)

from apps.merchants.models import Merchant


HIGH_VALUE_THRESHOLD = Decimal("100.00")


class ChannelSelector:

    @classmethod
    def _context_bonus(
        cls,
        channel,
        context,
    ):
        score = 0.0

        # -------------------
        # HIGH VALUE
        # -------------------

        if context.amount >= HIGH_VALUE_THRESHOLD:

            if channel == "whatsapp":
                score += 0.25

        # -------------------
        # ENGAGED
        # -------------------

        if context.has_click:

            if channel == "whatsapp":
                score += 0.20

        # -------------------
        # LATE ATTEMPT
        # -------------------

        if context.attempt_count >= 3:

            if channel == "whatsapp":
                score += 0.15

        # -------------------
        # INSUFFICIENT FUNDS
        # -------------------

        if (
            context.failure_reason
            == "insufficient_funds"
        ):

            if channel == "email":
                score += 0.10

        return score

    @classmethod
    def select(
        cls,
        context,
        candidates,
    ):

        metrics = get_channel_success_rate(
            context.merchant_id
        )

        best_channel = None
        best_score = -999

        for channel in candidates:

            metric = metrics.get(
                channel,
                {
                    "rate": 0.05,
                    "successes": 0,
                    "total": 0,
                    "revenue": 0,
                },
            )

            historical = metric["rate"]

            contextual = cls._context_bonus(
                channel,
                context,
            )

            score = (
                historical * 0.7
            ) + contextual

            if score > best_score:

                best_score = score
                best_channel = channel

        return best_channel