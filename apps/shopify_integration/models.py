from django.db import models
from django.utils import timezone


class ShopifyStore(models.Model):
    """
    Connected Shopify merchant store.
    """

    merchant = models.OneToOneField("merchants.Merchant", on_delete=models.CASCADE,related_name="shopify_store",)
    shop_id = models.BigIntegerField(unique=True,null=True,blank=True,)
    shop_name = models.CharField(max_length=255,blank=True, null=True,)
    shop_domain = models.CharField(max_length=255, unique=True,)
    myshopify_domain = models.CharField(max_length=255, blank=True, null=True,)
    email = models.EmailField(blank=True, null=True,)
    owner = models.CharField(max_length=255, blank=True, null=True,)

    phone = models.CharField(max_length=100,blank=True,null=True,)
    currency = models.CharField(max_length=20,blank=True, null=True,)
    country = models.CharField(max_length=100,blank=True, null=True,)
    timezone = models.CharField(max_length=100,blank=True, null=True,)
    plan_name = models.CharField(max_length=100,blank=True, null=True,)
   

    access_token = models.TextField()
    is_active = models.BooleanField(default=True,)

    uninstalled_at = models.DateTimeField(null=True, blank=True,)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    def mark_uninstalled(self):
        self.is_active = False
        self.uninstalled_at = timezone.now()

        self.save(
            update_fields=[
                "is_active",
                "uninstalled_at",
            ]
        )

    def __str__(self):
        return self.shop_domain


class ShopifyWebhookEvent(models.Model):
    """
    Webhook idempotency + auditing.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"

    webhook_id = models.CharField(max_length=255, unique=True,)
    topic = models.CharField(max_length=100,)
    shop_domain = models.CharField(max_length=255,)

    payload = models.JSONField()
    status = models.CharField(max_length=20,choices=Status.choices,default=Status.PENDING,)

    processed_at = models.DateTimeField(null=True, blank=True,)
    error = models.TextField(blank=True,)
    created_at = models.DateTimeField(auto_now_add=True,)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["topic"]
            ),
            models.Index(
                fields=["shop_domain"]
            ),
            models.Index(
                fields=["status"]
            ),
            models.Index(
                fields=["created_at"]
            ),
            models.Index(
                fields=["topic", "shop_domain"]
            ),
        ]

    def mark_processed(self):
        self.status = self.Status.PROCESSED
        self.processed_at = timezone.now()

        self.save(
            update_fields=[
                "status",
                "processed_at",
            ]
        )

    def mark_failed(self, error: str):
        self.status = self.Status.FAILED
        self.error = error

        self.save(
            update_fields=[
                "status",
                "error",
            ]
        )

    def __str__(self):
        return (
            f"{self.topic} "
            f"({self.shop_domain})"
        )