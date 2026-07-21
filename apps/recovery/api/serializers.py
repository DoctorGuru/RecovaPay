from rest_framework import serializers

from apps.recovery.models import (
    Recovery,
    RecoveryAttempt,
)


class RecoveryAttemptSerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = RecoveryAttempt

        fields = [
            "id",
            "attempt_number",
            "channel",
            "template",
            "status",
            "sent_at",
        ]


class RecoveryListSerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = Recovery

        fields = [
            "id",
            "order_id",
            "amount",
            "currency",
            "failure_reason",
            "status",
            "attempt_count",
            "max_attempts",
            "created_at",
            "next_attempt_at",
            "recovered_at",
        ]


class RecoveryDetailSerializer(
    serializers.ModelSerializer
):

    attempts = RecoveryAttemptSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = Recovery

        fields = [
            "id",
            "order_id",
            "amount",
            "currency",
            "failure_reason",
            "status",

            "email",
            "phone",

            "attempt_count",
            "max_attempts",

            "last_attempt_at",
            "next_attempt_at",

            "recovered_at",
            "amount_recovered",

            "priority",
            "timezone",

            "created_at",
            "updated_at",

            "attempts",
        ]