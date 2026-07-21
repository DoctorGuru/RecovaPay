from django.db.models import Count

from apps.analytics.models import RecoveryOutcome
from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)


def get_hourly_success_rates(
    merchant_id,
):
    """
    Returns:

    {
        8: {
            "rate": 0.22,
            "successes": 11,
            "total": 50,
        }
    }
    """

    sent = (
        MessageLog.objects
        .filter(
            merchant_id=merchant_id,
            status=MessageStatus.SENT,
        )
    )

    sent_map = {}

    for msg in sent:

        if not msg.sent_at:
            continue

        hour = msg.sent_at.hour

        sent_map[hour] = (
            sent_map.get(hour, 0)
            + 1
        )

    outcomes = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant_id
        )
    )

    success_map = {}

    for outcome in outcomes:

        hour = outcome.created_at.hour

        success_map[hour] = (
            success_map.get(hour, 0)
            + 1
        )

    result = {}

    for hour, total in sent_map.items():

        successes = success_map.get(
            hour,
            0,
        )

        result[hour] = {
            "rate": (
                (successes + 1)
                /
                (total + 2)
            ),
            "successes": successes,
            "total": total,
        }

    return result