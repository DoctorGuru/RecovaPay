from django.urls import path

from .views import ingest_shopify

urlpatterns = [
    path("shopify/", ingest_shopify),
]