from django.urls import path

from .views import CheckoutAPI, PaymentStatusAPI, RetryPaymentAPI
from .webhooks import paystack_webhook


urlpatterns = [
    path("checkout/", CheckoutAPI.as_view()),
    path("webhooks/paystack/", paystack_webhook),
    path("retry/<str:reference>/", RetryPaymentAPI.as_view(),),
    path("status/<str:reference>/", PaymentStatusAPI.as_view(),),
]