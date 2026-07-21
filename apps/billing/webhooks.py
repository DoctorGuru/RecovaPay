from django.http import HttpResponse
from rest_framework.views import APIView

from apps.billing.providers import get_provider


class BillingWebhookView(APIView):
    """
    Entry point for billing provider webhooks.
    """

    authentication_classes = ()
    permission_classes = ()

    provider_name = None

    def post(self, request):
        provider = get_provider(self.provider_name)

        provider.handle_webhook(request)

        return HttpResponse(status=200)