import uuid

from django.db import models
from django.utils import timezone


# =====================================================
# SUBSCRIPTION
# =====================================================

class SubscriptionStatus(models.TextChoices):
    """
    Lifecycle of a merchant subscription.
    """

    PENDING = "pending", "Pending"
    TRIAL = "trial", "Trial"
    ACTIVE = "active", "Active"
    PAST_DUE = "past_due", "Past Due"
    SUSPENDED = "suspended", "Suspended"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"


class BillingInterval(models.TextChoices):
    """
    Supported billing intervals.
    """

    MONTHLY = "monthly", "Monthly"
    YEARLY = "yearly", "Yearly"

class BillingProvider(models.TextChoices):
    """
    Supported billing providers.
    """

    SHOPIFY = "shopify", "Shopify"

    # Future providers
    PAYSTACK = "paystack", "Paystack"
    PADDLE = "paddle", "Paddle"
    
   

class SubscriptionPlan(models.Model):
    """
    Internal subscription plan.

    This model defines the application's
    features and limits only.

    Billing providers define the actual
    prices through SubscriptionPlanProvider.
    """

    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,)
    name = models.CharField(max_length=100, unique=True,)
    description = models.TextField(blank=True,)

    recovery_limit = models.PositiveIntegerField(null=True,blank=True,
        help_text="Maximum recoveries allowed during one billing cycle.",
    )

    is_unlimited = models.BooleanField(default=False,)
    is_active = models.BooleanField(default=True,)

    metadata = models.JSONField(default=dict,blank=True,)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    class Meta:
        ordering = [
            "name",
        ]

    def __str__(self):
        return self.name



class SubscriptionPlanProvider(models.Model):
    """
    Maps a plan to a billing provider.
    """

    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,)
    plan = models.ForeignKey(SubscriptionPlan,on_delete=models.CASCADE,related_name="provider_configs",)

    provider = models.CharField(max_length=50,choices=BillingProvider.choices,)
    external_product_id = models.CharField(max_length=255,blank=True,)
    external_price_id = models.CharField(max_length=255,)

    currency = models.CharField(max_length=10,default="USD",)
    interval = models.CharField(max_length=20, choices=BillingInterval.choices,)
    amount = models.DecimalField(max_digits=10,decimal_places=2,)
    metadata = models.JSONField(default=dict,blank=True,)

    is_active = models.BooleanField(default=True,)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "plan",
                    "provider",
                ],
                name="unique_plan_provider",
            )
        ]

        indexes = [
            models.Index(
                fields=[
                    "provider",
                ],
            ),
            models.Index(
                fields=[
                    "external_price_id",
                ],
            ),
        ]

    def __str__(self):
        return f"{self.plan.name} ({self.provider})"

        
class MerchantSubscription(models.Model):
    """
    Represents the current subscription owned by a merchant.

    A merchant may have only one active subscription record.
    The subscription tracks billing periods, lifecycle state,
    provider identifiers and renewal dates.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    merchant = models.OneToOneField(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="subscription",
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )

    status = models.CharField(
        max_length=20,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.PENDING,
    )

    provider = models.CharField(
        max_length=50,
        choices=BillingProvider.choices,
        blank=True,
        db_index=True,
        help_text="Billing provider managing this subscription.",
    )

    provider_customer_id = models.CharField(
        max_length=255,
        blank=True,
    )

    provider_subscription_id = models.CharField(
        max_length=255,
        blank=True,
    )

    current_period_start = models.DateTimeField()

    current_period_end = models.DateTimeField()

    next_billing_at = models.DateTimeField()

    trial_ends_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["next_billing_at"]),
            models.Index(fields=["provider"]),
            models.Index(fields=["provider_subscription_id"]),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    current_period_end__gt=models.F("current_period_start")
                ),
                name="subscription_period_valid",
            ),
        ]

    def __str__(self):
        return f"{self.merchant.name} • {self.plan.name}"
    
# =====================================================
# INVOICE
# =====================================================

class InvoiceStatus(models.TextChoices):
    """
    Lifecycle of an invoice.
    """

    DRAFT = "draft", "Draft"
    OPEN = "open", "Open"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    VOID = "void", "Void"


class InvoiceType(models.TextChoices):
    """
    Purpose of an invoice.
    """

    SUBSCRIPTION = "subscription", "Subscription"
    USAGE = "usage", "Usage"


class Invoice(models.Model):
    """
    Canonical billing record.

    Every charge made by the platform should originate
    from an invoice. One invoice may have multiple
    payment attempts.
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

    subscription = models.ForeignKey(
        MerchantSubscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )

    invoice_number = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )
    
    invoice_type = models.CharField(
        max_length=20,
        choices=InvoiceType.choices,
        default=InvoiceType.SUBSCRIPTION,
    )

    description = models.CharField(
        max_length=255,
        blank=True,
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
        default=InvoiceStatus.OPEN,
    )

    period_start = models.DateTimeField()

    period_end = models.DateTimeField()

    due_at = models.DateTimeField()

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["merchant"]),
            models.Index(fields=["subscription"]),
            models.Index(fields=["status"]),
            models.Index(fields=["due_at"]),
            models.Index(fields=["invoice_number"]),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="invoice_amount_gte_zero",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    period_end__gt=models.F("period_start")
                ),
                name="invoice_period_valid",
            ),
        ]

    def __str__(self):
        return self.invoice_number
    
# =====================================================
# PAYMENT ATTEMPT
# =====================================================

class PaymentStatus(models.TextChoices):
    """
    Lifecycle of a payment attempt.
    """

    PENDING = "pending", "Pending"
    SUCCESS = "success", "Success"
    FAILED = "failed", "Failed"


class PaymentAttempt(models.Model):
    """
    Represents a single attempt to collect payment for an invoice.

    An invoice may have multiple payment attempts due to retries,
    payment failures or customer actions.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="payment_attempts",
    )

    provider = models.CharField(
        max_length=50,
        choices=BillingProvider.choices,
        db_index=True,
    )

    provider_reference = models.CharField(
        max_length=255,
        unique=True,
        help_text="Reference generated by our payment provider.",
    )

    provider_transaction_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="Transaction ID returned by the provider after payment.",
    )

    payment_url = models.URLField(
        blank=True,
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    currency = models.CharField(
        max_length=10,
    )

    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )

    failure_reason = models.TextField(
        blank=True,
    )

    attempted_at = models.DateTimeField(
        default=timezone.now,
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    provider_payload = models.JSONField(
        default=dict,
        blank=True,
        help_text="Raw payload received from the payment provider.",
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["invoice"]),
            models.Index(fields=["status"]),
            models.Index(fields=["provider"]),
            models.Index(fields=["provider_reference"]),
            models.Index(fields=["provider_transaction_id"]),
            models.Index(fields=["completed_at"]),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="payment_attempt_amount_gte_zero",
            ),
        ]

    def __str__(self):
        return (
            f"{self.provider} | "
            f"{self.provider_reference} | "
            f"{self.status}"
        )