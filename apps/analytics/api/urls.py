from django.urls import path

from .views import (
    # DASHBOARD
    DashboardSummaryAPI,
    ChannelPerformanceAPI,
    TemplatePerformanceAPI,
    RevenueTrendAPI,

    # OBSERVABILITY
    RecoverySummaryAPI,
    FailureBreakdownAPI,
    ChannelAttemptsAPI,
)

urlpatterns = [
    # ------------------------
    # DASHBOARD (PRIMARY APIs)
    # ------------------------
    path("dashboard/summary/", DashboardSummaryAPI.as_view()),
    path("dashboard/channels/", ChannelPerformanceAPI.as_view()),
    path("dashboard/templates/", TemplatePerformanceAPI.as_view()),
    path("dashboard/revenue-trend/", RevenueTrendAPI.as_view()),

    # ------------------------
    # OBSERVABILITY (SECONDARY)
    # ------------------------
    path("debug/recovery-summary/", RecoverySummaryAPI.as_view()),
    path("debug/failures/", FailureBreakdownAPI.as_view()),
    path("debug/channel-attempts/", ChannelAttemptsAPI.as_view()),
]