from django.urls import include, path

from .views import HealthView

urlpatterns = [

    path("health/", HealthView.as_view(), name="health",),
    path("accounts/", include("apps.accounts.api.urls"),),
    path("recovery/", include("apps.recovery.api.urls"),),
    path("api/ingestion/", include("apps.ingestion.api.urls"),),
    
    
]