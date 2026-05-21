from django.db import models
from django.utils import timezone


class PaymentStatus(models.TextChoices):
    FAILED = "failed"
    SUCCEEDED = "succeeded"


class Payment(models.Model):
    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="payments",
    )

    external_id = models.CharField(max_length=255)
    order_id = models.CharField(max_length=255, blank=True)

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10)

    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
    )

    source = models.CharField(max_length=50)  # shopify, paystack

    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("external_id", "source")
