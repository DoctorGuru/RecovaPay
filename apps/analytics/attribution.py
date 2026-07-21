from apps.messaging.models import (
    MessageLog,
    MessageStatus,
)


def get_last_touch_message(recovery_id):
    """
    Last-touch attribution.

    Returns the most recent
    successfully delivered message.
    """

    return (
        MessageLog.objects
        .filter(
            recovery_id=recovery_id,
            status=MessageStatus.SENT,
        )
        .order_by("-sent_at")
        .first()
    )