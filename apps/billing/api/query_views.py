from django.http import Http404

from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import (
    ListAPIView,
)
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.billing.api.permissions import IsMerchantUser
from apps.billing.api.serializers import (
    SubscriptionSerializer,
    InvoiceSerializer,
    PaymentSerializer,
)

from apps.billing.subscriptions.selectors import (
    get_subscription_for_merchant,
)

from apps.billing.invoices.selectors import (
    get_merchant_invoices,
    get_invoice_for_merchant,
)

from apps.billing.payments.selectors import (
    get_merchant_payments,
    get_payment_for_merchant,
)

class SubscriptionView(APIView):
    """
    Returns the authenticated merchant's subscription.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def get(self, request):
        subscription = get_subscription_for_merchant(
            request.user.merchant,
        )

        if subscription is None:
            raise Http404

        serializer = SubscriptionSerializer(subscription)

        return Response(serializer.data)
    
class InvoiceListView(ListAPIView):
    """
    List merchant invoices.
    """

    serializer_class = InvoiceSerializer

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def get_queryset(self):
        return get_merchant_invoices(
            self.request.user.merchant,
        )
    
class InvoiceDetailView(APIView):
    """
    Retrieve a single invoice.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def get(self, request, invoice_id):
        invoice = get_invoice_for_merchant(
            invoice_id=invoice_id,
            merchant=request.user.merchant,
        )

        if invoice is None:
            raise Http404

        serializer = InvoiceSerializer(invoice)

        return Response(serializer.data)
    
class PaymentListView(ListAPIView):
    """
    List payment attempts.
    """

    serializer_class = PaymentSerializer

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def get_queryset(self):
        return get_merchant_payments(
            self.request.user.merchant,
        )
    
class PaymentDetailView(APIView):
    """
    Retrieve a payment attempt.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def get(self, request, payment_id):
        payment = get_payment_for_merchant(
            payment_id=payment_id,
            merchant=request.user.merchant,
        )

        if payment is None:
            raise Http404

        serializer = PaymentSerializer(payment)

        return Response(serializer.data)