import json

from django.http import JsonResponse
from django.views import View

from apps.merchants.models import Merchant
from apps.billing.services import create_checkout_session


class CheckoutAPI(View):

    def post(self, request):
        data = json.loads(request.body)

        merchant = Merchant.objects.get(id=data["merchant_id"])

        session = create_checkout_session(
            merchant=merchant,
            amount=data["amount"],
            currency=data.get("currency", "USD"),
            email=data["email"],
        )

        return JsonResponse(session)
    
from apps.billing.services import retry_payment


class RetryPaymentAPI(View):

    def post(self, request, reference):

        retry_record = retry_payment(
            reference=reference,
        )

        return JsonResponse({
            "checkout_url": retry_record.payment_link,
            "reference": retry_record.provider_reference,
        })

from apps.billing.models import BillingRecord


class PaymentStatusAPI(View):

    def get(self, request, reference):

        try:
            record = BillingRecord.objects.get(
                provider_reference=reference
            )
        except BillingRecord.DoesNotExist:
            return JsonResponse(
                {"detail": "Not found"},
                status=404,
            )

        return JsonResponse({
            "status": record.status,
            "amount": str(record.amount),
            "currency": record.currency,
        })