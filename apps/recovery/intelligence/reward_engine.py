# apps/recovery/intelligence/reward_engine.py

from apps.analytics.models import (
    RecoveryOutcome,
)


class RewardEngine:

    SUCCESS_REWARD = 1.0

    FAILURE_REWARD = 0.0

    @classmethod
    def get_reward(
        cls,
        outcome: RecoveryOutcome,
    ):
        if outcome.recovered:
            return cls.SUCCESS_REWARD

        return cls.FAILURE_REWARD