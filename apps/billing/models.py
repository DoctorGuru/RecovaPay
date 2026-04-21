from django.db import models


class BillingLedger(models.Model):
    
    merchant = models.ForeignKey( "merchants.Merchant", on_delete=models.CASCADE, related_name="billing_entries",)
    recovery_event = models.OneToOneField( "analytics.RecoveryEvent", on_delete=models.PROTECT, related_name="billing_entry",)
    recovered_amount = models.DecimalField( max_digits=12, decimal_places=2, )
    billing_rate = models.DecimalField( max_digits=5, decimal_places=2, help_text="Percentage charged (e.g. 10.00 = 10%)", )
    billed_amount = models.DecimalField( max_digits=12, decimal_places=2, )
    billed = models.BooleanField(default=False)
    billed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        indexes = [
            models.Index(fields=["merchant", "billed"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.merchant_id} | {self.billed_amount}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["recovery_event"],
                name="unique_recovery_event_billing",
            )
        ]

from django.db import models


class PlanType(models.TextChoices):
    USAGE = "usage", "Usage-Based"
    SUBSCRIPTION = "subscription", "Subscription"


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    plan_type = models.CharField( max_length=20, choices=PlanType.choices,)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0,)
    usage_fee_percent = models.DecimalField( max_digits=5, decimal_places=2, default=0,)
    monthly_usage_cap = models.DecimalField(max_digits=12, decimal_places=2, default=0,)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.plan_type})"

class SubscriptionInvoice(models.Model):
    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="subscription_invoices",
    )

    plan = models.ForeignKey(
        "billing.SubscriptionPlan",
        on_delete=models.PROTECT,
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    billed = models.BooleanField(default=False)
    billed_at = models.DateTimeField(null=True, blank=True)

    period_start = models.DateTimeField()
    period_end = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)

