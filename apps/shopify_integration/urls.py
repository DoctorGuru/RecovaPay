from django.urls import path

from apps.shopify_integration.views_oauth import (
    install,
    callback,
)

from apps.shopify_integration.views_webhooks import (
    shopify_webhook,
)
from .views_billing import (
    ShopifyBillingConfirmView,
)
urlpatterns = [

    # OAuth

    path("install/", install, name="shopify-install",),
    path("callback/", callback, name="shopify-callback",),

    # Unified webhook endpoint
    path("webhooks/", shopify_webhook, name="shopify-webhook",),
    path(
    "billing/confirm/",
    ShopifyBillingConfirmView.as_view(),
    name="shopify-billing-confirm",
),
]