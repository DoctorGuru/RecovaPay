from apps.shopify_integration.webhooks.utils import create_event_or_skip
from apps.recovery.tasks import start_failed_payment_recovery_task

from apps.merchants.models import Merchant
from apps.orders.models import Order


def payment_failed(payload, shop, webhook_id):
    event, created = create_event_or_skip(
        webhook_id=webhook_id,
        topic="payments/fail",
        shop=shop,
        payload=payload,
    )

    if not created:
        return

    try:
        # -------------------------------------------------
        # 1️⃣ Get merchant (SAFE)
        # -------------------------------------------------
        merchant = Merchant.objects.filter(shop_domain=shop).first()

        if not merchant:
            event.mark_failed("Merchant not found")
            return

        # -------------------------------------------------
        # 2️⃣ Normalize / upsert order
        # -------------------------------------------------
        order, _ = Order.objects.update_or_create(
            shopify_order_id=payload.get("order_id"),
            defaults={
                "merchant": merchant,
                "customer_email": payload.get("email"),
                "customer_phone": payload.get("phone"),
                "payment_status": "FAILED",
                "is_recoverable": True,
            },
        )

        # -------------------------------------------------
        # 3️⃣ Extract customer identifier
        # -------------------------------------------------
        customer_identifier = (
            order.customer_phone or order.customer_email
        )

        if not customer_identifier:
            event.mark_processed()
            return

        # -------------------------------------------------
        # 4️⃣ Trigger recovery (Celery)
        # -------------------------------------------------
        start_failed_payment_recovery_task.delay(
            merchant_id=merchant.id,
            order_id=order.id,
            customer_identifier=customer_identifier,
        )

        event.mark_processed()

    except Exception as e:
        event.mark_failed(str(e))
        raise