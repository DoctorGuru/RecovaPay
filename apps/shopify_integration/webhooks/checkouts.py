from django.db import transaction
from django.utils import timezone
from django.conf import settings


from apps.shopify_integration.webhooks.utils import create_event_or_skip
from apps.analytics.ingestion import track_checkout_event
from apps.recovery.tasks import start_checkout_recovery_task
from apps.merchants.models import Merchant
from shared.utils import extract_customer_identifier


def checkout_update(payload, shop, webhook_id):
    """
    Production-grade Shopify checkout update webhook.
    Guarantees:
    - Idempotent ingestion
    - Transactional consistency
    - Safe async dispatch
    """

    event, created = create_event_or_skip(
        webhook_id=webhook_id,
        topic="checkouts/update",
        shop=shop,
        payload=payload,
    )

    # 🔥 HARD IDEMPOTENCY EXIT
    if not created:
        return

    try:
        with transaction.atomic():

            # -------------------------------------------------
            #  Resolve merchant (LOCKED READ)
            # -------------------------------------------------
            merchant = (
                Merchant.objects
                .select_for_update()
                .filter(shop_domain=shop)
                .first()
            )

            if not merchant:
                event.mark_failed("Merchant not found")
                return

            # -------------------------------------------------
            # Track checkout (SOURCE OF TRUTH)
            # -------------------------------------------------
            checkout = track_checkout_event(payload, shop)

            if not checkout:
                event.mark_failed("Checkout tracking failed")
                return

            # -------------------------------------------------
            #  Extract customer identifier (STRICT)
            # -------------------------------------------------
            customer_identifier = extract_customer_identifier(
                checkout,
                default_region=merchant.country_code  # 🔥 CRITICAL
            )

            if not customer_identifier:
                # No way to recover → not an error
                event.mark_processed()
                return

            # -------------------------------------------------
            # Canonical entity ID (CRITICAL)
            # -------------------------------------------------
            checkout_token = str(payload.get("id"))

            if not checkout_token:
                event.mark_failed("Missing checkout ID")
                return

            # -------------------------------------------------
            #  Defer async task UNTIL COMMIT
            # -------------------------------------------------
            def enqueue_recovery():

                start_checkout_recovery_task.delay(
                    merchant_id=merchant.id,
                    checkout_token=checkout_token,
                    customer_identifier=customer_identifier,
                )

            # -------------------------------------------------
            # EXECUTION DECISION (OUTSIDE FUNCTION)
            # -------------------------------------------------
            if settings.DEBUG:
                print("🔁 DIRECT EXECUTION (DEBUG MODE)")
                enqueue_recovery()
            else:
                print("🔁 REGISTERING ON_COMMIT")
                transaction.on_commit(enqueue_recovery)
            # -------------------------------------------------
            # Mark processed (INSIDE TX)
            # -------------------------------------------------
            event.mark_processed()

    except Exception as e:
        event.mark_failed(str(e))
        raise


