import uuid
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.conf import settings

from apps.merchants.models import Merchant
from apps.recovery.models import RecoveryAttemptLog
from apps.analytics.models import RecoveryEvent
from apps.billing.models import BillingLedger
from apps.orders.models import AbandonedCheckout

from apps.recovery.flows import execute_recovery_attempt
from apps.shopify_integration.webhooks.checkouts import checkout_update
from apps.shopify_integration.webhooks.orders import order_paid
from django.contrib.auth import get_user_model
from django.conf import settings

print("🔥 EAGER MODE:", settings.CELERY_TASK_ALWAYS_EAGER)


class Command(BaseCommand):
    help = "Run full end-to-end recovery + billing test"

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING("🚀 STARTING FULL SYSTEM TEST"))

        unique_id = uuid.uuid4().hex[:8]

        # -------------------------------------------------
        # 1️⃣ Create Merchant
        # -------------------------------------------------
        User = get_user_model()

        user = User.objects.create_user(
            email=f"test_{uuid.uuid4().hex}@example.com",
            password="testpass123"
        )

        merchant = Merchant.objects.create(
            name="Test Store",
            shop_domain=f"test_{unique_id}.myshopify.com",
            owner=user,
            is_active=True,
            is_installed=True,
            recovery_fee_percent=Decimal("10"),
            monthly_billing_cap=Decimal("1000"),
            timezone="Africa/Lagos",
            max_messages_per_customer_per_day=5,
            country_code="NG",  # 🔥 IMPORTANT for phone normalization
        )

        self.stdout.write("✅ Merchant created")

        # -------------------------------------------------
        # 2️⃣ Simulate checkout webhook
        # -------------------------------------------------
        checkout_payload = {
            "id": "checkout_123",
            "token": "checkout_123",
            "email": "test@example.com",
            "phone": "+2348000000000",
            "abandoned_checkout_url": "https://test.com/recover"
        }

        checkout_update(
            payload=checkout_payload,
            shop=merchant.shop_domain,
            webhook_id=f"wh_{uuid.uuid4().hex}",
        )
        print("🧾 CHECKOUTS:", list(AbandonedCheckout.objects.all().values()))

        logs = RecoveryAttemptLog.objects.filter(
            merchant=merchant,
            entity_type="abandoned_cart"
        )

        if logs.count() == 0:
            self.stdout.write(self.style.ERROR("❌ No recovery attempts created"))
            return

        # Expect full flow (3 steps)
        if logs.count() != 3:
            self.stdout.write(
                self.style.ERROR(f"❌ Expected 3 attempts, got {logs.count()}")
            )
            return

        self.stdout.write(f"✅ Recovery attempts created: {logs.count()}")

        # -------------------------------------------------
        # 3️⃣ Execute FIRST attempt
        # -------------------------------------------------
        attempt = logs.order_by("attempt_number").first()

        execute_recovery_attempt(attempt_id=attempt.id)

        attempt.refresh_from_db()

        if attempt.status not in ["delivered", "failed"]:
            self.stdout.write(self.style.ERROR("❌ Attempt not processed"))
            return

        event = RecoveryEvent.objects.first()

        if not event:
            self.stdout.write(self.style.ERROR("❌ No RecoveryEvent created"))
            return

        self.stdout.write("✅ RecoveryEvent logged")

        # -------------------------------------------------
        # 4️⃣ Simulate order paid (MATCH TOKEN)
        # -------------------------------------------------
        order_payload = {
            "id": "order_1001",
            "checkout_token": "checkout_123",  # 🔥 MUST MATCH
            "email": "test@example.com",
            "total_price": "150.00",
        }

        order_paid(
            payload=order_payload,
            shop=merchant.shop_domain,
            webhook_id="wh_2",
        )

        event.refresh_from_db()

        if not getattr(event, "recovered", False):
            self.stdout.write(self.style.ERROR("❌ Recovery NOT marked"))
            return

        self.stdout.write("✅ Recovery marked")

        # -------------------------------------------------
        # 5️⃣ Check billing
        # -------------------------------------------------
        ledger = BillingLedger.objects.first()

        if not ledger:
            self.stdout.write(self.style.ERROR("❌ Billing NOT created"))
            return

        if ledger.billed_amount <= 0:
            self.stdout.write(self.style.ERROR("❌ Billing amount invalid"))
            return

        self.stdout.write(f"✅ Billing created: {ledger.billed_amount}")

        # -------------------------------------------------
        # FINAL RESULT
        # -------------------------------------------------
        self.stdout.write(self.style.SUCCESS("🎉 FULL TEST PASSED"))