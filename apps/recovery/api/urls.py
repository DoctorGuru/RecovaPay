from django.urls import path

from .query_views import (
    RecoveryDetailView,
    RecoveryListView,
)

urlpatterns = [
    path(
        "cases/",
        RecoveryListView.as_view(),
        name="recovery-list",
    ),
    path(
        "cases/<uuid:id>/",
        RecoveryDetailView.as_view(),
        name="recovery-detail",
    ),
]