from django.http import JsonResponse
from django.views import View

from apps.analytics.api.auth import APIKeyAuthentication

# DASHBOARD (SOURCE OF TRUTH)
from apps.analytics.selectors import (
    get_dashboard_summary,
    get_channel_performance,
    get_template_performance,
    get_revenue_trend,
)

# OBSERVABILITY (EVENT-BASED)
from apps.analytics.selectors import (
    get_recovery_summary,
    get_failure_reason_breakdown,
    get_channel_attempts,
)


# =========================================================
# BASE AUTH VIEW
# =========================================================
class AuthenticatedAnalyticsView(View):
    """
    Base class for all analytics endpoints
    """

    def dispatch(self, request, *args, **kwargs):
        merchant, error = APIKeyAuthentication.authenticate(request)

        if error:
            return error

        request.merchant = merchant
        return super().dispatch(request, *args, **kwargs)


# =========================================================
# DASHBOARD APIs (USE THESE IN FRONTEND)
# =========================================================
class DashboardSummaryAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_dashboard_summary(request.merchant.id)
        return JsonResponse(data)


class ChannelPerformanceAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_channel_performance(request.merchant.id)
        return JsonResponse({"channels": data})


class TemplatePerformanceAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_template_performance(request.merchant.id)
        return JsonResponse({"templates": data})


class RevenueTrendAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        days = request.GET.get("days", 7)

        try:
            days = int(days)
        except ValueError:
            days = 7

        data = get_revenue_trend(
            merchant_id=request.merchant.id,
            days=days,
        )

        return JsonResponse({"trend": data})


# =========================================================
# OBSERVABILITY APIs (INTERNAL / DEBUG)
# =========================================================
class RecoverySummaryAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_recovery_summary(request.merchant.id)
        return JsonResponse(data)


class FailureBreakdownAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_failure_reason_breakdown(request.merchant.id)
        return JsonResponse({"failures": data})


class ChannelAttemptsAPI(AuthenticatedAnalyticsView):
    def get(self, request):
        data = get_channel_attempts(request.merchant.id)
        return JsonResponse({"attempts": data})