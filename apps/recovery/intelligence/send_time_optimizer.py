from apps.analytics.hourly_performance import (
    get_hourly_success_rates,
)

from apps.analytics.day_performance import (
    get_weekday_success_rates,
)


class SendTimeOptimizer:

    @classmethod
    def best_hour(
        cls,
        merchant_id,
    ):

        data = (
            get_hourly_success_rates(
                merchant_id
            )
        )

        if not data:
            return 10

        return max(
            data.items(),
            key=lambda x: x[1]["rate"],
        )[0]

    @classmethod
    def best_weekday(
        cls,
        merchant_id,
    ):

        data = (
            get_weekday_success_rates(
                merchant_id
            )
        )

        if not data:
            return None

        return max(
            data.items(),
            key=lambda x: x[1]["rate"],
        )[0]