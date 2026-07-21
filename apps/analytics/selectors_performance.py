from django.db.models import Count

from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)

from apps.analytics.models import (
    RecoveryOutcome,
)


# ------------------------
# BAYESIAN CONFIG
# ------------------------

PRIOR_SUCCESS_RATE = 0.10
PRIOR_WEIGHT = 20


def _bayesian_rate(
    successes: int,
    total: int,
):
    """
    Bayesian-smoothed conversion rate.

    Prevents tiny samples from
    dominating decision making.
    """

    numerator = (
        successes
        + (PRIOR_SUCCESS_RATE * PRIOR_WEIGHT)
    )

    denominator = (
        total
        + PRIOR_WEIGHT
    )

    return numerator / denominator


# ------------------------
# CHANNEL PERFORMANCE
# ------------------------

def get_channel_success_rate(
    merchant_id,
):
    """
    Bayesian channel conversion rates.

    Returns:

    {
        "email": {
            "score": 0.14,
            "successes": 45,
            "total": 300,
        }
    }
    """

    sent_data = (
        MessageLog.objects
        .filter(
            merchant_id=merchant_id,
            status=MessageStatus.SENT,
        )
        .values("channel")
        .annotate(total=Count("id"))
    )

    success_data = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant_id
        )
        .values("channel")
        .annotate(success=Count("id"))
    )

    success_map = {
        row["channel"]: row["success"]
        for row in success_data
    }

    result = {}

    for row in sent_data:

        channel = row["channel"]
        total = row["total"]

        success = success_map.get(
            channel,
            0,
        )

        score = _bayesian_rate(
            success,
            total,
        )

        result[channel] = {
            "score": score,
            "successes": success,
            "total": total,
        }

    return result

# ------------------------
# TEMPLATE PERFORMANCE
# ------------------------

def get_template_success_rate(
    merchant_id,
):
    """
    Bayesian template conversion rates.
    """

    sent_data = (
        MessageLog.objects
        .filter(
            merchant_id=merchant_id,
            status=MessageStatus.SENT,
        )
        .values("template")
        .annotate(total=Count("id"))
    )

    success_data = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant_id
        )
        .values("template")
        .annotate(success=Count("id"))
    )

    success_map = {
        row["template"]: row["success"]
        for row in success_data
    }

    result = {}

    for row in sent_data:

        template = row["template"]
        total = row["total"]

        success = success_map.get(
            template,
            0,
        )

        score = _bayesian_rate(
            success,
            total,
        )

        result[template] = {
            "score": score,
            "successes": success,
            "total": total,
        }

    return result