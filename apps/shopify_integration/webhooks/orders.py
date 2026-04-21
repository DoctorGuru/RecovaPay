from decimal import Decimal
from django.db import transaction

from apps.shopify_integration.webhooks.utils import create_event_or_skip
from apps.analytics.services import mark_entity_recovered
from apps.recovery.tasks import cancel_recovery_task

from apps.merchants.models import Merchant
from apps.orders.models import Order, AbandonedCheckout


def _safe_decimal(value):
    try:
        return Decimal(value)
    except Exception:
        return Decimal("0.00")


def order_paid(payload, shop, webhook_id):
    event, created = create_event_or_skip(
        webhook_id=webhook_id,
        topic="orders/paid",
        shop=shop,
        payload=payload,
    )

    if not created:
        return

    try:
        with transaction.atomic():

            # -------------------------------------------------
            # 1️⃣ Merchant
            # -------------------------------------------------
            merchant = Merchant.objects.filter(
                shop_domain=shop,
                is_active=True
            ).first()

            if not merchant:
                event.mark_failed("Merchant not found")
                return

            # -------------------------------------------------
            # 2️⃣ Normalize monetary value
            # -------------------------------------------------
            total_amount = _safe_decimal(payload.get("total_price"))

            # -------------------------------------------------
            # 3️⃣ Create / update Order (FIXED)
            # -------------------------------------------------
            order, _ = Order.objects.update_or_create(
                shopify_order_id=payload["id"],
                defaults={
                    "merchant": merchant,
                    "customer_email": payload.get("email"),
                    "customer_phone": payload.get("phone"),
                    "payment_status": "PAID",
                    "total_amount": total_amount,  # ✅ CRITICAL FIX
                },
            )

            # -------------------------------------------------
            # 4️⃣ Resolve checkout (CRITICAL FIX)
            # -------------------------------------------------
            checkout_token = payload.get("checkout_token")

            if not checkout_token:
                event.mark_processed()
                return

            checkout = AbandonedCheckout.objects.filter(
                shopify_checkout_id=checkout_token
            ).first()

            if not checkout:
                # No matching abandoned checkout → not a recovery
                event.mark_processed()
                return

            # -------------------------------------------------
            # 5️⃣ Mark recovery (CORRECT ENTITY)
            # -------------------------------------------------
            mark_entity_recovered(
                entity_id=str(checkout.id),  # 🔥 FORCE STRING MATCH
                merchant=merchant,
                amount=total_amount,
                entity_type="abandoned_cart",
            )

            # -------------------------------------------------
            # 6️⃣ Cancel future recovery attempts
            # -------------------------------------------------
            cancel_recovery_task.delay(
                entity_id=str(checkout.id),  # ✅ MUST match recovery system
                merchant_id=merchant.id,
            )

            # -------------------------------------------------
            # DONE
            # -------------------------------------------------
            event.mark_processed()

    except Exception as e:
        event.mark_failed(str(e))
        raise