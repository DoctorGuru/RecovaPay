from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [

    path("admin/", admin.site.urls),

    path("api/v1/", include("apps.platform_api.urls"),),
    path("developer/v1/", include("apps.developer_api.urls"),),
    path("internal/", include("apps.internal_api.urls"),),

    path("api/schema/", SpectacularAPIView.as_view(),name="schema",),
    path("api/docs/",SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui",),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc",),
    
]

