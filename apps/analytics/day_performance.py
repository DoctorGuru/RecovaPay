
from apps.analytics.models import (
    RecoveryOutcome,
)

from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)


def get_weekday_success_rates(
    merchant_id,
):

    sent_map = {}
    success_map = {}

    sent = (
        MessageLog.objects
        .filter(
            merchant_id=merchant_id,
            status=MessageStatus.SENT,
        )
    )

    for msg in sent:

        if not msg.sent_at:
            continue

        day = msg.sent_at.weekday()

        sent_map[day] = (
            sent_map.get(day, 0)
            + 1
        )

    outcomes = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant_id
        )
    )

    for outcome in outcomes:

        day = outcome.created_at.weekday()

        success_map[day] = (
            success_map.get(day, 0)
            + 1
        )

    result = {}

    for day, total in sent_map.items():

        successes = success_map.get(
            day,
            0,
        )

        result[day] = {
            "rate": (
                (successes + 1)
                /
                (total + 2)
            ),
            "successes": successes,
            "total": total,
        }

    return result