from django.db import models
from django.conf import settings
import pytz


class Merchant(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="merchants"
    )

    name = models.CharField(max_length=255)

    shop_domain = models.CharField(
        max_length=255,
        unique=True,
        help_text="myshopify.com domain"
    )

    access_token = models.CharField(max_length=255, null=True, blank=True)

    recovery_fee_percent = models.DecimalField(
    max_digits=5,
    decimal_places=2,
    default=10.00,)

    monthly_billing_cap = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=10000,
    )

    # ---------------- Shopify Billing ----------------

    shopify_recurring_charge_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    usage_line_item_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    # ---------------- Installation ----------------

    is_active = models.BooleanField(default=True)

    is_installed = models.BooleanField(
        default=False,
        help_text="Whether Shopify app is installed"
    )
    installed_at = models.DateTimeField(null=True, blank=True)
    uninstalled_at = models.DateTimeField(null=True, blank=True)

    # ---------------- Plans ----------------

    subscription_plan = models.ForeignKey(
        "billing.SubscriptionPlan",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    subscription_active = models.BooleanField(default=False)

    # ---------------- Messaging Preferences ----------------

    prefer_whatsapp = models.BooleanField(default=False)
    prefer_email = models.BooleanField(default=True)
    prefer_sms = models.BooleanField(default=True)
    country_code = models.CharField(max_length=2, default="US")

    quiet_hours_start = models.TimeField(
        default="22:00",
        help_text="Do not send messages after this time (merchant local time)"
    )

    quiet_hours_end = models.TimeField(
        default="08:00",
        help_text="Do not send messages before this time (merchant local time)"
    )

    max_messages_per_customer_per_day = models.PositiveIntegerField(
        default=3,
        help_text="Throttle recovery messages per customer per day"
    )

    timezone = models.CharField(
        max_length=50,
        default="UTC",
        choices=[(tz, tz) for tz in pytz.all_timezones],
    )

    # ---------------- Timestamps ----------------

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ---------------- Indexing ----------------

    class Meta:
        indexes = [
            models.Index(fields=["shop_domain"]),
            models.Index(fields=["owner"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.shop_domain})"
    
