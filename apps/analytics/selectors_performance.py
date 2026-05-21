from django.db.models import Count

from apps.messaging.models import MessageLog, MessageStatus
from apps.analytics.models import RecoveryOutcome


# ------------------------
# CHANNEL PERFORMANCE
# ------------------------
def get_channel_success_rate(merchant_id):
    """
    Conversion rate per channel:
    (recoveries attributed to channel) / (messages sent via channel)
    """

    # Total messages sent per channel
    sent_data = (
        MessageLog.objects
        .filter(
            merchant_id=merchant_id,
            status=MessageStatus.SENT,
        )
        .values("channel")
        .annotate(total=Count("id"))
    )

    # Successful recoveries per channel (true attribution)
    success_data = (
        RecoveryOutcome.objects
        .filter(merchant_id=merchant_id)
        .values("channel")
        .annotate(success=Count("id"))
    )

    success_map = {row["channel"]: row["success"] for row in success_data}

    result = {}

    for row in sent_data:
        channel = row["channel"]
        total = row["total"]
        success = success_map.get(channel, 0)

        result[channel] = success / total if total > 0 else 0

    return result


# ------------------------
# TEMPLATE PERFORMANCE
# ------------------------
def get_template_success_rate(merchant_id):
    """
    Conversion rate per template:
    (recoveries attributed to template) / (messages sent using template)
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
        .filter(merchant_id=merchant_id)
        .values("template")
        .annotate(success=Count("id"))
    )

    success_map = {row["template"]: row["success"] for row in success_data}

    result = {}

    for row in sent_data:
        template = row["template"]
        total = row["total"]
        success = success_map.get(template, 0)

        result[template] = success / total if total > 0 else 0

    return result