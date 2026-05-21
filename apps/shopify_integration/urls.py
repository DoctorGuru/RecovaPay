from django.urls import path
from apps.shopify_integration.views_webhooks import (
    shopify_payment_failed_webhook,
    shopify_payment_success_webhook,
    shopify_orders_webhook,
)

urlpatterns = [
    path("webhooks/payment-failed/", shopify_payment_failed_webhook,),
    path("webhooks/payment-success/", shopify_payment_success_webhook,),
    path("webhooks/orders/", shopify_orders_webhook),
]