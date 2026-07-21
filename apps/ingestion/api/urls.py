from django.urls import path

from apps.ingestion.api.views import (
    ShopifyWebhookView,
)

urlpatterns = [
    path("shopify/<uuid:merchant_id>/", ShopifyWebhookView.as_view(), name="shopify-webhook",),
]