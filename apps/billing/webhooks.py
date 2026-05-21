import json

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.billing.services import handle_payment_webhook


@csrf_exempt
def paystack_webhook(request):

    if request.method != "POST":
        return HttpResponse(status=405)

    payload = json.loads(request.body)

    handle_payment_webhook(
        provider_name="paystack",
        request=request,
        payload=payload,
    )

    return HttpResponse(status=200)