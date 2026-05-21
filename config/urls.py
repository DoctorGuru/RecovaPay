from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/analytics/", include("apps.analytics.api.urls"),),
    path("api/shopify/", include("apps.shopify_integration.urls"),),
    path("", include("apps.recovery.links.urls")),
    path("ingestion/", include("apps.ingestion.urls")),
    path("api/billing/", include("apps.billing.portal.urls"),
),
]