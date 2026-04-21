from django.db import models


class RecoveryEvent(models.Model):
    """
    Immutable source of truth for ALL recovery attempts.

    Critical for:
    - Attribution (what recovered the order)
    - Billing (what to charge)
    - Analytics (performance tracking)

    IMPORTANT:
    entity_id MUST match Shopify identifiers:
    - checkout_token (for abandoned carts)
    - order_id or checkout_token (for failed payments)
    """

    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="recovery_events",
    )

    entity_type = models.CharField(
        max_length=30,
        choices=(
            ("abandoned_cart", "Abandoned Cart"),
            ("failed_payment", "Failed Payment"),
        ),
    )

    # 🔥 CRITICAL: This must store Shopify ID (NOT DB ID)
    entity_id = models.CharField(max_length=100)

    channel = models.CharField(
        max_length=20,
        choices=(
            ("sms", "SMS"),
            ("whatsapp", "WhatsApp"),
            ("email", "Email"),
        ),
    )

    # Messaging economics
    message_cost = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        default=0,
    )

    attempted = models.BooleanField(default=True)
    delivered = models.BooleanField(default=False)

    # Attribution
    recovered = models.BooleanField(default=False)

    recovered_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    occurred_at = models.DateTimeField()
    recovered_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            # Dashboard queries
            models.Index(fields=["merchant", "occurred_at"]),
            models.Index(fields=["merchant", "channel"]),
            models.Index(fields=["merchant", "entity_type", "entity_id", "occurred_at"]),

            # 🔥 CRITICAL for attribution lookup speed
            models.Index(fields=["entity_type", "entity_id"]),

            # Recovery queries
            models.Index(fields=["merchant", "recovered"]),

            # 🔥 HIGH VALUE: speeds up mark_entity_recovered
            models.Index(fields=["entity_id", "delivered", "recovered"]),
            
        ]

    def __str__(self):
        return f"{self.merchant_id} | {self.entity_type} | {self.channel}"
    
class RecoveryAnalyticsDaily(models.Model):
    """
    Pre-aggregated daily analytics for dashboards.
    """

    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="daily_recovery_stats",
    )

    date = models.DateField()

    # Core metrics
    recovered_orders = models.PositiveIntegerField(default=0)
    recovered_revenue = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    # Volume
    sms_sent = models.PositiveIntegerField(default=0)
    whatsapp_sent = models.PositiveIntegerField(default=0)
    email_sent = models.PositiveIntegerField(default=0)

    # Costs
    sms_cost = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    whatsapp_cost = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    email_cost = models.DecimalField(max_digits=10, decimal_places=4, default=0)

    # Revenue attribution
    sms_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    whatsapp_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    email_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = ("merchant", "date")
        indexes = [
            models.Index(fields=["merchant", "date"]),
        ]

    def __str__(self):
        return f"{self.merchant_id} | {self.date}"

