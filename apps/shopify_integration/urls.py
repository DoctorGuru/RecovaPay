from django.urls import path
from apps.shopify_integration.views_webhooks import shopify_webhook

urlpatterns = [
    path("webhooks/shopify/", shopify_webhook, name="shopify_webhook"),
]