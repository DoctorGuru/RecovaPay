from datetime import timedelta

from apps.recovery.intelligence.send_time_optimizer import (
    SendTimeOptimizer,
)


class TimingSelector:

    @classmethod
    def select_delay(
        cls,
        context,
    ):

        if context.has_click:
            return timedelta(hours=2)

        if context.is_high_value:
            return timedelta(hours=4)

        if (
            context.failure_reason
            == "insufficient_funds"
        ):
            return timedelta(hours=24)

        return timedelta(hours=6)

    @classmethod
    def best_send_hour(
        cls,
        context,
    ):
        return (
            SendTimeOptimizer.best_hour(
                context.merchant_id
            )
        )