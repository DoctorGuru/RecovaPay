from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.api.permissions import IsMerchantUser
from apps.billing.api.serializers import (
    CheckoutSerializer,
    ChangePlanSerializer,
)

from apps.billing.services import (
    start_checkout,
    cancel_merchant_subscription,
)

from apps.billing.subscriptions.selectors import (
    get_subscription_for_merchant,
    get_plan,
)

from apps.billing.subscriptions.services import (
    change_plan,
)


class CheckoutView(APIView):
    """
    Creates a hosted checkout session.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        merchant = request.user.merchant

        subscription = get_subscription_for_merchant(merchant)

        if subscription is None:
            raise ValidationError(
                {
                    "subscription": [
                        "Merchant does not have an active subscription."
                    ]
                }
            )

        plan = get_plan(
            serializer.validated_data["plan_id"],
        )

        payment = start_checkout(
            merchant=merchant,
            subscription=subscription,
            amount=plan.price,
            currency=plan.currency,
            provider_name=serializer.validated_data["provider"],
        )

        return Response(
            {
                "message": "Checkout session created successfully.",
                "payment_id": str(payment.id),
                "payment_url": payment.payment_url,
            },
            status=status.HTTP_201_CREATED,
        )


class ChangePlanView(APIView):
    """
    Changes the merchant's subscription plan.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def post(self, request):
        serializer = ChangePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        merchant = request.user.merchant

        subscription = get_subscription_for_merchant(merchant)

        if subscription is None:
            raise ValidationError(
                {
                    "subscription": [
                        "Merchant does not have an active subscription."
                    ]
                }
            )

        plan = get_plan(
            serializer.validated_data["plan_id"],
        )

        subscription = change_plan(
            subscription=subscription,
            new_plan=plan,
        )

        return Response(
            {
                "message": "Subscription updated successfully.",
                "subscription_id": str(subscription.id),
                "plan": subscription.plan.name,
                "status": subscription.status,
            },
            status=status.HTTP_200_OK,
        )


class CancelSubscriptionView(APIView):
    """
    Cancels the merchant's subscription.
    """

    permission_classes = (
        IsAuthenticated,
        IsMerchantUser,
    )

    def post(self, request):
        merchant = request.user.merchant

        subscription = get_subscription_for_merchant(merchant)

        if subscription is None:
            raise ValidationError(
                {
                    "subscription": [
                        "Merchant does not have an active subscription."
                    ]
                }
            )

        cancel_merchant_subscription(subscription)

        return Response(
            {
                "message": "Subscription cancelled successfully.",
            },
            status=status.HTTP_200_OK,
        )