import logging

from dateutil.relativedelta import relativedelta

from django.db import transaction
from django.utils import timezone


from apps.billing.models import (
    BillingInterval,
    MerchantSubscription,
    SubscriptionStatus,
)

logger = logging.getLogger(__name__)


# ==========================================================
# HELPERS
# ==========================================================

def _next_period(date, interval):
    if interval == BillingInterval.YEARLY:
        return date + relativedelta(years=1)

    return date + relativedelta(months=1)


# ==========================================================
# CREATE
# ==========================================================

@transaction.atomic
def create_subscription(
    *,
    merchant,
    plan,
    provider,
    provider_customer_id="",
    provider_subscription_id="",
):
    """
    Creates or replaces a merchant subscription.

    New subscriptions always begin in the PENDING state.
    They become ACTIVE only after the first successful payment.
    """

    now = timezone.now()

    period_end = _next_period(
        now,
        plan.interval,
    )

    subscription, created = (
        MerchantSubscription.objects.update_or_create(
            merchant=merchant,
            defaults={
                "plan": plan,
                "status": SubscriptionStatus.PENDING,
                "current_period_start": now,
                "current_period_end": period_end,
                "next_billing_at": period_end,
                "provider": provider,
                "provider_customer_id": provider_customer_id,
                "provider_subscription_id": provider_subscription_id,
            },
        )
    )

    logger.info(
        "billing.subscription.created",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": str(subscription.id),
            "created": created,
        },
    )

    return subscription


# ==========================================================
# ACTIVATE
# ==========================================================


@transaction.atomic
def activate_subscription(
    *,
    subscription: MerchantSubscription,
) -> MerchantSubscription:

    """
    Marks a subscription as active after payment succeeds.
    """

    if subscription.status == SubscriptionStatus.ACTIVE:
        return subscription

    subscription.status = SubscriptionStatus.ACTIVE

    subscription.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    logger.info(
        "billing.subscription.activated",
        extra={
            "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription


# ==========================================================
# SUSPEND
# ==========================================================

@transaction.atomic
def suspend_subscription(
    subscription: MerchantSubscription,
) -> MerchantSubscription:
    
    """
    Suspend subscription after payment failures.
    """

    if subscription.status == SubscriptionStatus.SUSPENDED:
        return subscription

    subscription.status = SubscriptionStatus.SUSPENDED

    subscription.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    logger.warning(
        "billing.subscription.suspended",
        extra={
            "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription


# ==========================================================
# CANCEL
# ==========================================================

@transaction.atomic
def cancel_subscription(
    subscription: MerchantSubscription,
) -> MerchantSubscription:
    
    """
    Permanently cancel a subscription.
    """

    if subscription.status == SubscriptionStatus.CANCELLED:
        return subscription

    subscription.status = SubscriptionStatus.CANCELLED
    subscription.cancelled_at = timezone.now()

    subscription.save(
        update_fields=[
            "status",
            "cancelled_at",
            "updated_at",
        ]
    )

    logger.info(
        "billing.subscription.cancelled",
        extra={
           "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription


# ==========================================================
# RENEW
# ==========================================================

@transaction.atomic
def renew_subscription(
    subscription: MerchantSubscription,
) -> MerchantSubscription:
    
    """
    Advances the subscription to the next billing cycle.
    """

    start = subscription.current_period_end

    end = _next_period(
        start,
        subscription.plan.interval,
    )

    subscription.current_period_start = start
    subscription.current_period_end = end
    subscription.next_billing_at = end
    subscription.status = SubscriptionStatus.ACTIVE

    subscription.save(
        update_fields=[
            "current_period_start",
            "current_period_end",
            "next_billing_at",
            "status",
            "updated_at",
        ]
    )

    logger.info(
        "billing.subscription.renewed",
        extra={
           "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription


# ==========================================================
# CHANGE PLAN
# ==========================================================

@transaction.atomic
def change_plan(
    *,
    subscription: MerchantSubscription,
    new_plan,
) -> MerchantSubscription:
    """
    Upgrade or downgrade a subscription.
    """

    old_plan = subscription.plan

    subscription.plan = new_plan

    subscription.save(
        update_fields=[
            "plan",
            "updated_at",
        ]
    )

    logger.info(
        "billing.subscription.plan_changed",
        extra={
            "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
            "old_plan": old_plan.name,
            "new_plan": new_plan.name,
        },
    )

    return subscription


# ==========================================================
# START TRIAL
# ==========================================================

@transaction.atomic
def start_trial(
    *,
    merchant,
    plan,
    trial_days=14,
):
    """
    Creates a trial subscription.
    """

    now = timezone.now()

    end = now + relativedelta(days=trial_days)

    subscription, _ = MerchantSubscription.objects.update_or_create(
        merchant=merchant,
        defaults={
            "plan": plan,
            "status": SubscriptionStatus.TRIAL,
            "current_period_start": now,
            "current_period_end": end,
            "next_billing_at": end,
            "trial_ends_at": end,
        },
    )

    logger.info(
        "billing.subscription.trial_started",
        extra={
            "merchant_id": str(subscription.merchant_id),
            "subscription_id": str(subscription.id),
        },
    )

    return subscription


# ==========================================================
# LIMIT CHECK
# ==========================================================

def has_remaining_recoveries(subscription):
    """
    Returns True if the merchant is still within
    their plan's recovery limit.
    """

    plan = subscription.plan

    if plan.is_unlimited:
        return True

    if plan.recovery_limit is None:
        return True

    from apps.analytics.models import RecoveryOutcome

    used = RecoveryOutcome.objects.filter(
        merchant=subscription.merchant,
        created_at__gte=subscription.current_period_start,
        created_at__lt=subscription.current_period_end,
    ).count()

    return used < plan.recovery_limit