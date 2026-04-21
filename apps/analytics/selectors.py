from django.db import models
from django.utils import timezone
from django.db.models import Sum, Count
from apps.analytics.models import RecoveryAnalyticsDaily
from apps.analytics.models import RecoveryEvent


def merchant_recovery_dashboard(merchant, days=30):
    days = max(1, min(days, 90))

    qs = list(
        RecoveryAnalyticsDaily.objects
        .filter(merchant=merchant)
        .order_by("-date")[:days]
    )

    totals = {
        "recovered_revenue": 0,
        "recovered_orders": 0,
        "sms_sent": 0,
        "whatsapp_sent": 0,
        "email_sent": 0,
        "sms_revenue": 0,
        "whatsapp_revenue": 0,
        "email_revenue": 0,
        "sms_cost": 0,
        "whatsapp_cost": 0,
        "email_cost": 0,
    }

    for d in qs:
        totals["sms_sent"] += d.sms_sent
        totals["whatsapp_sent"] += d.whatsapp_sent
        totals["email_sent"] += d.email_sent
        totals["sms_revenue"] += d.sms_revenue
        totals["whatsapp_revenue"] += d.whatsapp_revenue
        totals["email_revenue"] += d.email_revenue
        totals["sms_cost"] += d.sms_cost
        totals["whatsapp_cost"] += d.whatsapp_cost
        totals["email_cost"] += d.email_cost

    total_sent = totals["sms_sent"] + totals["whatsapp_sent"] + totals["email_sent"]

    return {
        "summary": {
            "recovered_revenue": totals["recovered_revenue"],
            "recovered_orders": totals["recovered_orders"],
            "recovered_orders_per_message_pct": (totals["recovered_orders"] / total_sent) * 100 if total_sent else 0,
        },
        "channels": {
            "sms": {
                "sent": totals["sms_sent"],
                "revenue": totals["sms_revenue"],
                "cost": totals["sms_cost"],
            },
            "whatsapp": {
                "sent": totals["whatsapp_sent"],
                "revenue": totals["whatsapp_revenue"],
                "cost": totals["whatsapp_cost"],
            },
            "email": {
                "sent": totals["email_sent"],
                "revenue": totals["email_revenue"],
                "cost": totals["email_cost"],
            },
        },
    }


def get_channel_performance(merchant, entity_type, days=7):
    since = timezone.now() - timezone.timedelta(days=days)

    qs = (
        RecoveryEvent.objects
        .filter(
            merchant=merchant,
            entity_type=entity_type,
            occurred_at__gte=since,
            delivered=True,
        )
        .values("channel")
        .annotate(
            sent=Count("id"),
            recovered=Count("id", filter=models.Q(recovered=True)),
            revenue=Sum("recovered_amount"),
        )
    )

    performance = {}
    for row in qs:
        sent = row["sent"] or 1
        performance[row["channel"]] = {
            "conversion_rate": row["recovered"] / sent,
            "revenue": row["revenue"] or 0,
        }

    return performance