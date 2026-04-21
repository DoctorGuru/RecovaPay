from django.db import models
from django.utils import timezone


class ShopifyStore(models.Model):
    merchant = models.OneToOneField(
        "merchants.Merchant",
        on_delete=models.CASCADE,
        related_name="shopify_store",
    )
    shop_domain = models.CharField(max_length=255, unique=True)
    access_token = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uninstalled_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.shop_domain


class ShopifyWebhookEvent(models.Model):
    """
    Ensures idempotency, auditing, replay, and Shopify retry safety.
    """

    webhook_id = models.CharField(max_length=255, unique=True)
    topic = models.CharField(max_length=100)
    shop_domain = models.CharField(max_length=255)

    payload = models.JSONField()
    processed_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["topic", "shop_domain"]),
        ]

    def mark_processed(self):
        self.processed_at = timezone.now()
        self.save(update_fields=["processed_at"])

    def mark_failed(self, error: str):
        self.error = error
        self.save(update_fields=["error"])

