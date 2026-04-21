from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.merchants.models import Merchant
from apps.orders.models import Order, AbandonedCheckout
from apps.recovery.flows import (
    schedule_recovery_flow,
    cancel_recovery_for_entity,
)
from apps.recovery.models import RecoveryAttemptLog


# ---------------------------------------------------
# CHECKOUT RECOVERY
# ---------------------------------------------------

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)

def start_checkout_recovery_task(self, merchant_id, checkout_token, customer_identifier):
    
    try:
        with transaction.atomic():

            merchant = (
                Merchant.objects
                .select_for_update()
                .get(id=merchant_id)
            )

            checkout = (
                AbandonedCheckout.objects
                .select_for_update()
                .filter(shopify_checkout_id=checkout_token)
                .first()
            )

            if not checkout:
                return

            # -------------------------------------------------
            # 🔥 IDEMPOTENCY GUARD (CRITICAL)
            # -------------------------------------------------
            already_scheduled = RecoveryAttemptLog.objects.filter(
                merchant=merchant,
                entity_type="abandoned_cart",
                entity_id=str(checkout.id),
            ).exists()

            if already_scheduled:
                return

            # -------------------------------------------------
            # 🔥 BUSINESS GUARD (VERY IMPORTANT)
            # -------------------------------------------------
            if getattr(checkout, "is_completed", False):
                return

            schedule_recovery_flow(
                merchant=merchant,
                entity=checkout,
                entity_type="abandoned_cart",
                customer_identifier=customer_identifier,
            )

    except Merchant.DoesNotExist:
        return


# ---------------------------------------------------
# FAILED PAYMENT RECOVERY
# ---------------------------------------------------

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def start_failed_payment_recovery_task(self, merchant_id, order_id, customer_identifier):

    try:
        with transaction.atomic():

            merchant = (
                Merchant.objects
                .select_for_update()
                .get(id=merchant_id)
            )

            order = (
                Order.objects
                .select_for_update()
                .get(id=order_id)
            )

            # -------------------------------------------------
            # 🔥 IDEMPOTENCY GUARD
            # -------------------------------------------------
            already_scheduled = RecoveryAttemptLog.objects.filter(
                merchant=merchant,
                entity_type="failed_payment",
                entity_id=str(order.id),
            ).exists()

            if already_scheduled:
                return

            # -------------------------------------------------
            # 🔥 BUSINESS GUARD
            # -------------------------------------------------
            if getattr(order, "is_paid", False):
                return

            schedule_recovery_flow(
                merchant=merchant,
                entity=order,
                entity_type="failed_payment",
                customer_identifier=customer_identifier,
            )

    except (Merchant.DoesNotExist, Order.DoesNotExist):
        return


# ---------------------------------------------------
# CANCEL RECOVERY
# ---------------------------------------------------

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def cancel_recovery_task(self, entity_id, merchant_id):

    # cancellation is safe → no need for heavy locking
    cancel_recovery_for_entity(
        entity_id=str(entity_id),
        merchant_id=merchant_id,
    )