import uuid
from decimal import Decimal

from django.db import models
from django.utils import timezone


class BillingStatus(models.TextChoices):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    EXPIRED = "expired"


class BillingRecord(models.Model):
    """
    Represents a single invoice / charge attempt
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="billing_records",
    )

    recovery = models.ForeignKey(
        "analytics.RecoveryOutcome",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")

    email = models.EmailField()

    # routing
    provider = models.CharField(max_length=50)
    region = models.CharField(max_length=10)

    # provider linkage
    provider_reference = models.CharField(max_length=255, unique=True)
    payment_link = models.URLField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=BillingStatus.choices,
        default=BillingStatus.PENDING,
    )
    failure_reason = models.TextField(blank=True)

    retry_count = models.PositiveIntegerField(default=0)

    last_retry_at = models.DateTimeField(null=True, blank=True)

    expires_at = models.DateTimeField(null=True, blank=True)

    paid_at = models.DateTimeField(null=True, blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=["merchant", "status"]),
            models.Index(fields=["provider_reference"]),
        ]


class SubscriptionStatus(models.TextChoices):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    SUSPENDED = "suspended"
    CANCELED = "canceled"
    EXPIRED = "expired"

class SubscriptionPlan(models.Model):
    """
    SaaS pricing plan
    """

    name = models.CharField(max_length=100)

    monthly_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    currency = models.CharField(
        max_length=10,
        default="USD",
    )

    max_recoveries = models.IntegerField(
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(default=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class MerchantSubscription(models.Model):
    """
    Active merchant subscription
    """

    merchant = models.OneToOneField(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="subscription",
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
    )

    status = models.CharField(
        max_length=20,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.ACTIVE,
    )

    started_at = models.DateTimeField(auto_now_add=True)

    current_period_start = models.DateTimeField()

    current_period_end = models.DateTimeField()

    next_billing_at = models.DateTimeField()

    canceled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.merchant.name} Subscription"
    

class UsageBillingConfig(models.Model):
    """
    Percentage-based billing
    """

    merchant = models.OneToOneField(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="usage_billing",
    )

    percentage_fee = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=5.00,
    )

    minimum_invoice_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=10,
    )

    billing_cycle_days = models.IntegerField(default=30)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)


class InvoiceStatus(models.TextChoices):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    VOID = "void"

class Invoice(models.Model):
    """
    Canonical billing invoice
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="invoices",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    currency = models.CharField(
        max_length=10,
        default="USD",
    )

    status = models.CharField(
        max_length=20,
        choices=InvoiceStatus.choices,
        default=InvoiceStatus.PENDING,
    )

    retry_count = models.PositiveIntegerField(default=0)

    last_retry_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    failure_reason = models.TextField(blank=True)

    grace_period_ends_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    billing_type = models.CharField(max_length=20)

    period_start = models.DateTimeField()

    period_end = models.DateTimeField()

    due_at = models.DateTimeField()

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)