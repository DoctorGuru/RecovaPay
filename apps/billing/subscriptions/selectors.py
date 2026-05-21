from django.utils import timezone
from datetime import timedelta

from apps.billing.models import (
    MerchantSubscription,
    SubscriptionStatus,
)


# ==========================================
# GET MERCHANT SUBSCRIPTION
# ==========================================
def get_merchant_subscription(
    merchant,
):
    """
    Returns merchant subscription
    """

    return (
        MerchantSubscription.objects
        .select_related("plan")
        .filter(
            merchant=merchant,
        )
        .first()
    )


# ==========================================
# GET ACTIVE SUBSCRIPTIONS
# ==========================================
def get_active_subscriptions():
    """
    Returns all active subscriptions
    """

    return (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.ACTIVE,
        )
    )


# ==========================================
# GET DUE SUBSCRIPTIONS
# ==========================================
def get_due_subscriptions():
    """
    Subscriptions ready for renewal
    """

    now = timezone.now()

    return (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.ACTIVE,
            next_billing_at__lte=now,
        )
    )


# ==========================================
# GET PAST DUE SUBSCRIPTIONS
# ==========================================
def get_past_due_subscriptions():
    """
    Past due subscriptions
    """

    return (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.PAST_DUE,
        )
    )


# ==========================================
# GET CANCELLED SUBSCRIPTIONS
# ==========================================
def get_cancelled_subscriptions():
    """
    Cancelled subscriptions
    """

    return (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.CANCELLED,
        )
    )


# ==========================================
# GET EXPIRING SUBSCRIPTIONS
# ==========================================
def get_expiring_subscriptions(
    days=3,
):
    """
    Subscriptions expiring soon
    """

    now = timezone.now()

    future = now + timedelta(days=days)

    return (
        MerchantSubscription.objects
        .select_related(
            "merchant",
            "plan",
        )
        .filter(
            status=SubscriptionStatus.ACTIVE,
            current_period_end__lte=future,
            current_period_end__gte=now,
        )
    )