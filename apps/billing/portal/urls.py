from django.urls import path

from apps.billing.portal.views import (
    BillingHistoryAPI,
    SubscriptionDetailsAPI,
    UsageBillingAPI,
    RetryInvoiceAPI,
)

urlpatterns = [
    path("history/", BillingHistoryAPI.as_view(),),

    path("subscription/", SubscriptionDetailsAPI.as_view(),),

    path("usage/", UsageBillingAPI.as_view(),),

    path("retry/<str:reference>/", RetryInvoiceAPI.as_view(),),
]