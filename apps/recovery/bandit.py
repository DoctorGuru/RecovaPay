import random

from apps.analytics.selectors_performance import (
    get_channel_success_rate,
    get_template_success_rate,
)
from apps.recovery.models import BanditConfig, Recovery
from apps.analytics.models import RecoveryOutcome


DEFAULT_EPSILON = 0.2
MIN_SIGNAL_THRESHOLD = 0.01


def _get_epsilon(merchant):
    config = BanditConfig.objects.filter(
        merchant=merchant
    ).only("exploration_rate").first()

    return config.exploration_rate if config else DEFAULT_EPSILON


# ------------------------
# TEMPLATE BANDIT
# ------------------------
def choose_template_bandit(merchant, recovery_id, candidates):
    """
    ε-greedy + fatigue-aware template selection
    """

    if not candidates:
        raise ValueError("No template candidates provided")

    recovery = (
        Recovery.objects
        .filter(id=recovery_id)
        .only("used_templates")
        .first()
    )

    used = set(recovery.used_templates or [])

    # ------------------------
    # FILTER USED TEMPLATES
    # ------------------------
    available = [t for t in candidates if t not in used]

    # reset if exhausted
    if not available:
        available = candidates
        used = set()

    epsilon = _get_epsilon(merchant)

    # ------------------------
    # EXPLORE
    # ------------------------
    if random.random() < epsilon:
        chosen = random.choice(available)

    # ------------------------
    # EXPLOIT
    # ------------------------
    else:
        rates = get_template_success_rate(merchant.id)

        scored = [
            (t, rates.get(t, 0))
            for t in available
        ]

        best_template, best_score = max(
            scored,
            key=lambda x: x[1]
        )

        if best_score <= MIN_SIGNAL_THRESHOLD:
            chosen = random.choice(available)
        else:
            chosen = best_template

    # ------------------------
    # UPDATE FATIGUE MEMORY
    # ------------------------
    used.add(chosen)

    Recovery.objects.filter(id=recovery_id).update(
        used_templates=list(used)
    )

    return chosen


# ------------------------
# CHANNEL BANDIT
# ------------------------
def choose_channel_bandit(merchant, candidates):
    """
    ε-greedy channel optimization
    """

    if not candidates:
        raise ValueError("No channel candidates provided")

    epsilon = _get_epsilon(merchant)

    # ------------------------
    # EXPLORE
    # ------------------------
    if random.random() < epsilon:
        return random.choice(candidates)

    # ------------------------
    # EXPLOIT
    # ------------------------
    rates = get_channel_success_rate(merchant.id)

    if not rates:
        return random.choice(candidates)

    scored = [
        (c, rates.get(c, 0))
        for c in candidates
    ]

    best_channel, best_score = max(
        scored,
        key=lambda x: x[1]
    )

    # weak signal fallback
    if best_score <= MIN_SIGNAL_THRESHOLD:
        return random.choice(candidates)

    return best_channel


def reward_from_outcome(outcome: RecoveryOutcome):
    """
    Converts recovery outcome into reward signal
    """

    return 1.0