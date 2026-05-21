from django.urls import path
from apps.recovery.links.views import RecoveryLinkRedirectView

urlpatterns = [
    path("r/<str:token>/", RecoveryLinkRedirectView.as_view()),
]