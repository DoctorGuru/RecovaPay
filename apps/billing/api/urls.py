from django.urls import path

from .command_views import (
    CancelSubscriptionView,
    ChangePlanView,
    CheckoutView,
)

from .query_views import (
    InvoiceDetailView,
    InvoiceListView,
    PaymentDetailView,
    PaymentListView,
    SubscriptionView,
)


urlpatterns = [
    # ==========================================================
    # Subscription
    # ==========================================================
    path(
        "subscription/",
        SubscriptionView.as_view(),
        name="billing-subscription",
    ),
    path(
        "subscription/change-plan/",
        ChangePlanView.as_view(),
        name="billing-change-plan",
    ),
    path(
        "subscription/cancel/",
        CancelSubscriptionView.as_view(),
        name="billing-cancel-subscription",
    ),

    # ==========================================================
    # Checkout
    # ==========================================================
    path(
        "checkout/",
        CheckoutView.as_view(),
        name="billing-checkout",
    ),

    # ==========================================================
    # Invoices
    # ==========================================================
    path(
        "invoices/",
        InvoiceListView.as_view(),
        name="billing-invoice-list",
    ),
    path(
        "invoices/<uuid:invoice_id>/",
        InvoiceDetailView.as_view(),
        name="billing-invoice-detail",
    ),

    # ==========================================================
    # Payments
    # ==========================================================
    path(
        "payments/",
        PaymentListView.as_view(),
        name="billing-payment-list",
    ),
    path(
        "payments/<uuid:payment_id>/",
        PaymentDetailView.as_view(),
        name="billing-payment-detail",
    ),
]