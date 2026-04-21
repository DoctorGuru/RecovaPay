from django.urls import path
from .views import select_plan, confirm_subscription

urlpatterns = [
    path("select-plan/", select_plan),
    path("confirm/", confirm_subscription),
]