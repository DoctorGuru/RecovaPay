from rest_framework import serializers


class ShopifyWebhookSerializer(serializers.Serializer):
    """
    Generic serializer for Shopify webhooks.

    Shopify sends different payloads depending on the webhook topic,
    therefore we simply accept arbitrary JSON.
    """

    payload = serializers.JSONField(required=False)