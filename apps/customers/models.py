from django.db import models

from apps.merchants.models import Merchant


class Customer(models.Model):
    """
    Merchant customer.

    Platform-agnostic model that can be synchronized
    from Shopify, Stripe, WooCommerce, Paddle, etc.
    """

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="customers",
    )

    external_id = models.CharField(
        max_length=255,
    )

    source = models.CharField(
        max_length=50,
        default="shopify",
    )

    email = models.EmailField()

    first_name = models.CharField(
        max_length=255,
        blank=True,
    )

    last_name = models.CharField(
        max_length=255,
        blank=True,
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
        null=True,
    )

    accepts_marketing = models.BooleanField(
        default=False,
    )

    verified_email = models.BooleanField(
        default=False,
    )

    orders_count = models.PositiveIntegerField(
        default=0,
    )

    total_spent = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
    )

    currency = models.CharField(
        max_length=10,
        blank=True,
    )

    state = models.CharField(
        max_length=100,
        blank=True,
    )

    country = models.CharField(
        max_length=100,
        blank=True,
    )

    tags = models.TextField(
        blank=True,
    )

    created_at_platform = models.DateTimeField(
        null=True,
        blank=True,
    )

    updated_at_platform = models.DateTimeField(
        null=True,
        blank=True,
    )

    last_synced_at = models.DateTimeField(
        auto_now=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        unique_together = (
            "merchant",
            "source",
            "external_id",
        )

        indexes = [
            models.Index(
                fields=[
                    "merchant",
                    "email",
                ]
            ),
            models.Index(
                fields=[
                    "merchant",
                    "external_id",
                ]
            ),
            models.Index(
                fields=[
                    "source",
                ]
            ),
        ]

    def __str__(self):
        return self.email