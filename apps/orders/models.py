from django.db import models
from django.utils import timezone

from apps.merchants.models import Merchant
from .constants import PaymentStatus, RecoveryStatus


class Order(models.Model):
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    shopify_order_id = models.CharField(max_length=100, db_index=True)
    shopify_checkout_id = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    customer_email = models.EmailField(null=True, blank=True)
    customer_phone = models.CharField(max_length=30, null=True, blank=True)

    currency = models.CharField(max_length=10, default="USD")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices
    )

    recovered_from_checkout = models.ForeignKey(
        "orders.AbandonedCheckout",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="recovered_orders",
    )

    recovery_status = models.CharField(
        max_length=20,
        choices=RecoveryStatus.choices,
        default=RecoveryStatus.NOT_ELIGIBLE,
    )

    is_recoverable = models.BooleanField(default=False)

    recovered_at = models.DateTimeField(null=True, blank=True)
    recovered_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    recovered_via = models.CharField(
        max_length=20,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("merchant", "shopify_order_id")
        indexes = [
            models.Index(fields=["merchant", "payment_status"]),
            models.Index(fields=["merchant", "recovery_status"]),
            models.Index(fields=["merchant", "recovered_at"]),
        ]

    def __str__(self):
        return f"{self.shopify_order_id} ({self.payment_status})"


class AbandonedCheckout(models.Model):
    shopify_checkout_id = models.CharField(max_length=255, unique=True)

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="abandoned_checkouts"
    )

    customer_email = models.EmailField(null=True, blank=True)
    customer_phone = models.CharField(max_length=50, blank=True)

    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10)

    checkout_url = models.URLField()

    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(null=True, blank=True)
    abandoned_at = models.DateTimeField(null=True, blank=True)

    is_recovered = models.BooleanField(default=False)

    def mark_abandoned(self):
        if not self.abandoned_at:
            self.abandoned_at = timezone.now()
            self.save(update_fields=["abandoned_at"])

    