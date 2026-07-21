from django.shortcuts import get_object_or_404

from apps.billing.models import (
    SubscriptionPlan,
    SubscriptionPlanProvider,
)


PLAN_QS = (
    SubscriptionPlan.objects.filter(
        is_active=True,
    )
)


def get_plan(
    plan_id,
):
    """
    Return an active subscription plan.
    """

    return get_object_or_404(
        PLAN_QS,
        id=plan_id,
    )


def get_active_plans():
    """
    Return all active plans.
    """

    return PLAN_QS.order_by("name")


def get_provider_config(
    *,
    plan,
    provider,
):
    """
    Return the provider configuration for a plan.
    """

    return get_object_or_404(
        SubscriptionPlanProvider,
        plan=plan,
        provider=provider,
        is_active=True,
    )


def get_provider_configs(
    plan,
):
    """
    Return all provider configurations for a plan.
    """

    return SubscriptionPlanProvider.objects.filter(
        plan=plan,
        is_active=True,
    )