from rest_framework import serializers

from apps.billing.models import (
    Invoice,
    MerchantSubscription,
    PaymentAttempt,
)


# ==========================================================
# SUBSCRIPTION
# ==========================================================

class SubscriptionSerializer(serializers.ModelSerializer):
    """
    Merchant subscription details.
    """

    plan_name = serializers.CharField(
        source="plan.name",
        read_only=True,
    )

    plan_price = serializers.DecimalField(
        source="plan.price",
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    currency = serializers.CharField(
        source="plan.currency",
        read_only=True,
    )

    interval = serializers.CharField(
        source="plan.interval",
        read_only=True,
    )

    class Meta:
        model = MerchantSubscription
        fields = (
            "id",
            "status",
            "plan_name",
            "plan_price",
            "currency",
            "interval",
            "current_period_start",
            "current_period_end",
            "next_billing_at",
        )


# ==========================================================
# INVOICE
# ==========================================================

class InvoiceSerializer(serializers.ModelSerializer):
    """
    Merchant invoice.
    """

    class Meta:
        model = Invoice
        fields = (
            "id",
            "invoice_number",
            "amount",
            "currency",
            "status",
            "due_at",
            "paid_at",
            "created_at",
        )


# ==========================================================
# PAYMENT
# ==========================================================

class PaymentSerializer(serializers.ModelSerializer):
    """
    Merchant payment attempt.
    """

    class Meta:
        model = PaymentAttempt
        fields = (
            "id",
            "provider",
            "amount",
            "currency",
            "status",
            "payment_url",
            "attempted_at",
            "completed_at",
        )


# ==========================================================
# CHECKOUT
# ==========================================================

class CheckoutSerializer(serializers.Serializer):
    """
    Starts a checkout session.
    """

    plan_id = serializers.UUIDField()

    provider = serializers.CharField(
        max_length=50,
    )


# ==========================================================
# UPDATE SUBSCRIPTION
# ==========================================================

class ChangePlanSerializer(serializers.Serializer):
    """
    Request payload for changing a subscription plan.
    """

    plan_id = serializers.UUIDField()

    def validate_plan_id(self, value):
        """
        Additional validation may be added here in the future,
        such as preventing archived plans or restricted upgrades.
        """
        return value