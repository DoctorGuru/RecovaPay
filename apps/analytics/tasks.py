from django.db.models import Sum
from django.utils.timezone import localdate

from apps.analytics.models import RecoveryEvent, RecoveryAnalyticsDaily


def aggregate_daily_recovery(merchant, date=None):
    date = date or localdate()

    events = RecoveryEvent.objects.filter(
        merchant=merchant,
        occurred_at__date=date,
    )

    recovered = events.filter(recovered=True)

    analytics, _ = RecoveryAnalyticsDaily.objects.get_or_create(
        merchant=merchant,
        date=date,
    )

    analytics.recovered_orders = recovered.count()
    analytics.recovered_revenue = (
        recovered.aggregate(total=Sum("recovered_amount"))["total"] or 0
    )

    for channel in ( "sms", "whatsapp", "email"):
        channel_events = events.filter(channel=channel)
        channel_recovered = recovered.filter(channel=channel)

        setattr(analytics, f"{channel}_sent", channel_events.count())
        setattr(
            analytics,
            f"{channel}_revenue",
            channel_recovered.aggregate(
                total=Sum("recovered_amount")
            )["total"] or 0,
        )
        setattr(
            analytics,
            f"{channel}_cost",
            channel_events.aggregate(
                total=Sum("message_cost")
            )["total"] or 0,
        )

    analytics.save()
