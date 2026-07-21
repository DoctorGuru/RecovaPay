# apps/recovery/bandit.py

import math
import random

from apps.analytics.models import RecoveryOutcome
from apps.analytics.selectors_performance import (
    get_channel_success_rate,
    get_template_success_rate,
)

from apps.recovery.models import (
    BanditConfig,
    Recovery,
)


DEFAULT_EPSILON = 0.20

MIN_OBSERVATIONS = 20


# ---------------------------------------------------
# EXPLORATION
# ---------------------------------------------------

def _get_epsilon(merchant):

    config = (
        BanditConfig.objects
        .filter(
            merchant=merchant
        )
        .only("exploration_rate")
        .first()
    )

    base = (
        config.exploration_rate
        if config
        else DEFAULT_EPSILON
    )

    total_outcomes = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant.id
        )
        .count()
    )

    if total_outcomes <= 0:
        return base

    return max(
        0.05,
        base / math.sqrt(total_outcomes),
    )


# ---------------------------------------------------
# CONFIDENCE
# ---------------------------------------------------

def _confidence_weight(total):

    if total <= 0:
        return 0.0

    return min(
        total / MIN_OBSERVATIONS,
        1.0,
    )


# ---------------------------------------------------
# SCORING
# ---------------------------------------------------

def _score(metric):

    rate = metric["rate"]

    revenue = metric["revenue"]

    total = metric["total"]

    confidence = _confidence_weight(
        total
    )

    revenue_score = min(
        revenue / 10000,
        1.0,
    )

    return (
        (rate * 0.7)
        +
        (revenue_score * 0.3)
    ) * confidence


# ---------------------------------------------------
# TEMPLATE BANDIT
# ---------------------------------------------------

def choose_template_bandit(
    merchant,
    recovery_id,
    candidates,
):

    if not candidates:
        raise ValueError(
            "No template candidates provided"
        )

    recovery = (
        Recovery.objects
        .filter(id=recovery_id)
        .only("used_templates")
        .first()
    )

    used = set(
        recovery.used_templates or []
    )

    available = [
        t
        for t in candidates
        if t not in used
    ]

    if not available:
        available = candidates
        used = set()

    epsilon = _get_epsilon(
        merchant
    )

    if random.random() < epsilon:

        chosen = random.choice(
            available
        )

    else:

        metrics = (
            get_template_success_rate(
                merchant.id
            )
        )

        best_score = -1
        chosen = None

        for template in available:

            metric = metrics.get(
                template,
                {
                    "rate": 0.05,
                    "successes": 0,
                    "total": 0,
                    "revenue": 0,
                },
            )

            score = _score(metric)

            if score > best_score:
                best_score = score
                chosen = template

        if chosen is None:
            chosen = random.choice(
                available
            )

    used.add(chosen)

    Recovery.objects.filter(
        id=recovery_id
    ).update(
        used_templates=list(used)
    )

    return chosen


# ---------------------------------------------------
# CHANNEL BANDIT
# ---------------------------------------------------

def choose_channel_bandit(
    merchant,
    candidates,
):

    if not candidates:
        raise ValueError(
            "No channel candidates provided"
        )

    epsilon = _get_epsilon(
        merchant
    )

    if random.random() < epsilon:
        return random.choice(
            candidates
        )

    metrics = (
        get_channel_success_rate(
            merchant.id
        )
    )

    best_score = -1
    chosen = None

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

        score = _score(metric)

        if score > best_score:
            best_score = score
            chosen = channel

    if chosen is None:
        return random.choice(
            candidates
        )

    return chosen


# ---------------------------------------------------
# REWARD
# ---------------------------------------------------

def reward_from_outcome(
    outcome,
):

    amount = float(
        outcome.amount or 0
    )

    return 1.0 + min(
        amount / 1000,
        5.0,
    )