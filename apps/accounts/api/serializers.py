

from rest_framework import serializers


class CurrentUserSerializer(serializers.Serializer):

    id = serializers.UUIDField()
    email = serializers.EmailField()

    first_name = serializers.CharField()
    last_name = serializers.CharField()

    role = serializers.CharField()

    is_verified = serializers.BooleanField()

    merchant_id = serializers.UUIDField(
        source="merchant.id",
        allow_null=True,
    )

    merchant_name = serializers.CharField(
        source="merchant.name",
        allow_null=True,
    )