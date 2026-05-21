from datetime import timedelta

from django.db.models import Count, Sum
from django.utils import timezone

from apps.recovery.links.models import RecoveryLinkClick
from apps.recovery.models import Recovery, RecoveryStatus
from apps.analytics.models import RecoveryOutcome, RecoveryMetric


# =========================================================
# CORE KPI (EVENT-BASED - LEGACY / OBSERVABILITY)
# =========================================================
def get_recovery_summary(merchant_id: int) -> dict:
    """
    Event-based KPIs (useful for debugging, not source of truth)
    """

    queryset = RecoveryMetric.objects.filter(
        merchant_id=merchant_id
    )

    total_created = queryset.filter(
        event_type="recovery.created"
    ).count()

    total_succeeded = queryset.filter(
        event_type="recovery.succeeded"
    ).count()

    revenue_recovered = queryset.filter(
        event_type="recovery.succeeded"
    ).aggregate(
        total=Sum("amount")
    )["total"] or 0

    recovery_rate = (
        (total_succeeded / total_created) * 100
        if total_created > 0 else 0
    )

    return {
        "total_recoveries": total_created,
        "successful_recoveries": total_succeeded,
        "recovery_rate": round(recovery_rate, 2),
        "revenue_recovered": float(revenue_recovered),
    }


# =========================================================
# EVENT-LEVEL ANALYTICS (DEBUGGING / INTERNAL)
# =========================================================
def get_channel_attempts(merchant_id: int) -> list:
    """
    Attempts per channel (NOT conversion)
    """

    queryset = (
        RecoveryMetric.objects
        .filter(
            merchant_id=merchant_id,
            event_type="recovery.attempted",
        )
        .values("channel")
        .annotate(attempts=Count("id"))
        .order_by("-attempts")
    )

    return list(queryset)


def get_failure_reason_breakdown(merchant_id: int) -> list:
    queryset = (
        RecoveryMetric.objects
        .filter(
            merchant_id=merchant_id,
            event_type="recovery.created",
        )
        .values("failure_reason")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    return list(queryset)


def get_attempt_distribution(merchant_id: int) -> list:
    queryset = (
        RecoveryMetric.objects
        .filter(
            merchant_id=merchant_id,
            event_type="recovery.attempted",
        )
        .values("metadata__attempt")
        .annotate(count=Count("id"))
        .order_by("metadata__attempt")
    )

    return list(queryset)


def get_recent_revenue_trend(merchant_id: int, days: int = 7) -> dict:
    since = timezone.now() - timedelta(days=days)

    revenue = (
        RecoveryMetric.objects
        .filter(
            merchant_id=merchant_id,
            event_type="recovery.succeeded",
            created_at__gte=since,
        )
        .aggregate(total=Sum("amount"))
    )["total"] or 0

    return {
        "days": days,
        "revenue_recovered": float(revenue),
    }


# =========================================================
# CLICK / ENGAGEMENT SIGNALS
# =========================================================
def get_link_stats(recovery_id):
    clicks = RecoveryLinkClick.objects.filter(
        link__recovery_id=recovery_id
    )

    return {
        "total_clicks": clicks.count(),
        "has_click": clicks.exists(),
    }


# =========================================================
# DASHBOARD (SOURCE OF TRUTH - USE THIS IN UI)
# =========================================================
def get_dashboard_summary(merchant_id):
    total = Recovery.objects.filter(
        merchant_id=merchant_id
    ).count()

    recovered = Recovery.objects.filter(
        merchant_id=merchant_id,
        status=RecoveryStatus.RECOVERED,
    ).count()

    revenue = (
        RecoveryOutcome.objects
        .filter(merchant_id=merchant_id)
        .aggregate(total=Sum("amount"))["total"] or 0
    )

    return {
        "total_recoveries": total,
        "successful_recoveries": recovered,
        "recovery_rate": (recovered / total) if total else 0,
        "recovered_amount": float(revenue),
    }


def get_channel_performance(merchant_id):
    """
    TRUE channel performance (conversion + revenue)
    """

    data = (
        RecoveryOutcome.objects
        .filter(merchant_id=merchant_id)
        .values("channel")
        .annotate(
            success=Count("id"),
            revenue=Sum("amount"),
        )
    )

    return [
        {
            "channel": row["channel"],
            "success": row["success"],
            "revenue": float(row["revenue"] or 0),
        }
        for row in data
    ]


def get_template_performance(merchant_id):
    """
    TRUE template performance (conversion + revenue)
    """

    data = (
        RecoveryOutcome.objects
        .filter(merchant_id=merchant_id)
        .values("template")
        .annotate(
            success=Count("id"),
            revenue=Sum("amount"),
        )
    )

    return [
        {
            "template": row["template"],
            "success": row["success"],
            "revenue": float(row["revenue"] or 0),
        }
        for row in data
    ]


def get_revenue_trend(merchant_id, days=7):
    since = timezone.now() - timedelta(days=days)

    data = (
        RecoveryOutcome.objects
        .filter(
            merchant_id=merchant_id,
            created_at__gte=since,
        )
        .extra(select={"day": "date(created_at)"})
        .values("day")
        .annotate(revenue=Sum("amount"))
        .order_by("day")
    )

    return [
        {
            "date": row["day"],
            "revenue": float(row["revenue"] or 0),
        }
        for row in data
    ]