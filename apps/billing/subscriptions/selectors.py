from django.db.models import QuerySet
from django.utils import timezone

from django.shortcuts import get_object_or_404


from apps.billing.models import (
    MerchantSubscription,
    SubscriptionStatus,
    SubscriptionPlan,
)


# ==========================================================
# BASE QUERYSET
# ==========================================================

SUBSCRIPTION_QS = (
    MerchantSubscription.objects
    .select_related(
        "merchant",
        "plan",
    )
)


# ==========================================================
# SINGLE SUBSCRIPTION
# ==========================================================

def get_subscription(
    subscription_id,
) -> MerchantSubscription | None:
    """
    Returns a subscription by ID.
    """

    return SUBSCRIPTION_QS.filter(
        id=subscription_id,
    ).first()


def get_subscription_for_merchant(
    merchant,
) -> MerchantSubscription | None:
    """
    Returns the merchant's subscription.
    """

    return SUBSCRIPTION_QS.filter(
        merchant=merchant,
    ).first()


def get_active_subscription(
    merchant,
) -> MerchantSubscription | None:
    """
    Returns the merchant's active subscription.
    """

    return SUBSCRIPTION_QS.filter(
        merchant=merchant,
        status=SubscriptionStatus.ACTIVE,
    ).first()


def get_trial_subscription(
    merchant,
) -> MerchantSubscription | None:
    """
    Returns the merchant's trial subscription.
    """

    return SUBSCRIPTION_QS.filter(
        merchant=merchant,
        status=SubscriptionStatus.TRIAL,
    ).first()


# ==========================================================
# COLLECTIONS
# ==========================================================

def get_due_for_renewal() -> QuerySet[MerchantSubscription]:
    """
    Returns subscriptions due for renewal.
    """

    now = timezone.now()

    return SUBSCRIPTION_QS.filter(
        status=SubscriptionStatus.ACTIVE,
        next_billing_at__lte=now,
    )


def get_expired_trials() -> QuerySet[MerchantSubscription]:
    """
    Returns trial subscriptions that have expired.
    """

    now = timezone.now()

    return SUBSCRIPTION_QS.filter(
        status=SubscriptionStatus.TRIAL,
        current_period_end__lte=now,
    )


def get_suspended_subscriptions() -> QuerySet[MerchantSubscription]:
    """
    Returns suspended subscriptions.
    """

    return SUBSCRIPTION_QS.filter(
        status=SubscriptionStatus.SUSPENDED,
    )


def get_cancelled_subscriptions() -> QuerySet[MerchantSubscription]:
    """
    Returns cancelled subscriptions.
    """

    return SUBSCRIPTION_QS.filter(
        status=SubscriptionStatus.CANCELLED,
    )


def get_plan(plan_id):
    """
    Return an active subscription plan.
    """
    return get_object_or_404(
        SubscriptionPlan,
        id=plan_id,
        is_active=True,
    )


def get_active_plans() -> QuerySet[SubscriptionPlan]:
    """
    Returns all active subscription plans.
    """
    return SubscriptionPlan.objects.filter(
        is_active=True,
    ).order_by("price")