import logging

from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
)

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ingestion.api.serializers import (
    ShopifyWebhookSerializer,
)
from apps.ingestion.services import (
    process_payment_failure,
    process_payment_success,
)
from apps.merchants.models import Merchant

logger = logging.getLogger(__name__)


@extend_schema(
    tags=["Shopify Webhooks"],
)
class ShopifyWebhookView(APIView):
    """
    Receives Shopify webhook events for a merchant.

    This endpoint is intentionally unauthenticated because Shopify
    cannot authenticate using JWT. Authenticity should instead be
    verified using Shopify HMAC validation (performed by middleware
    or a request validator before processing the payload).
    """

    authentication_classes = []
    permission_classes = []
    serializer_class = ShopifyWebhookSerializer

    @extend_schema(
        operation_id="shopify_webhook",
        summary="Receive Shopify webhook",
        description=(
            "Processes Shopify webhook events for payment successes "
            "and payment failures."
        ),
        request=ShopifyWebhookSerializer,
        responses={
            200: OpenApiResponse(description="Webhook processed successfully."),
            404: OpenApiResponse(description="Merchant not found."),
            500: OpenApiResponse(description="Webhook processing failed."),
        },
    )
    def post(self, request, merchant_id):
        """
        Process a Shopify webhook payload.
        """

        try:
            merchant = Merchant.objects.get(
                id=merchant_id,
                is_active=True,
            )

        except Merchant.DoesNotExist:
            logger.warning(
                "shopify.webhook.merchant_not_found",
                extra={
                    "merchant_id": str(merchant_id),
                },
            )

            return Response(
                {
                    "detail": "Merchant not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        payload = request.data

        try:
            process_payment_failure(
                platform="shopify",
                merchant=merchant,
                payload=payload,
            )

            process_payment_success(
                platform="shopify",
                merchant=merchant,
                payload=payload,
            )

        except Exception:
            logger.exception(
                "shopify.webhook.processing_failed",
                extra={
                    "merchant_id": str(merchant.id),
                },
            )

            return Response(
                {
                    "detail": "Webhook processing failed.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        logger.info(
            "shopify.webhook.processed",
            extra={
                "merchant_id": str(merchant.id),
            },
        )

        return Response(
            {
                "status": "ok",
            },
            status=status.HTTP_200_OK,
        )