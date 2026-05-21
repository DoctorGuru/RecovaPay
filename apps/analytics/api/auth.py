from django.http import JsonResponse

from apps.merchants.models import MerchantAPIKey


class APIKeyAuthentication:
    """
    Header: Authorization: Bearer <key>
    """

    @staticmethod
    def authenticate(request):
        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return None, JsonResponse(
                {"error": "Missing API key"},
                status=401
            )

        key = auth_header.split(" ")[1]

        api_key = MerchantAPIKey.objects.select_related("merchant").filter(
            key=key,
            is_active=True,
            merchant__is_active=True,
        ).first()

        if not api_key:
            return None, JsonResponse(
                {"error": "Invalid API key"},
                status=401
            )

        return api_key.merchant, None