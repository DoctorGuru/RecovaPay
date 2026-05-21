from django.db import models
from django.utils import timezone as dj_timezone
import secrets
import uuid

class BillingType(models.TextChoices):
    SUBSCRIPTION = "subscription"
    USAGE = "usage"

class Merchant(models.Model):
    """
    Core merchant entity (tenant)
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=255)

    email = models.EmailField(null=True, blank=True,)

    is_active = models.BooleanField(default=True)

    # ------------------------
    # REGION / CONFIG
    # ------------------------
    timezone = models.CharField(max_length=50, default="UTC")
    currency = models.CharField(max_length=10, default="USD")

    # ------------------------
    # BILLING / PLAN (future-ready)
    # ------------------------
    billing_type = models.CharField(
        max_length=20,
        choices=BillingType.choices,
        default=BillingType.SUBSCRIPTION,
    )
    is_billing_active = models.BooleanField(default=False)

    # ------------------------
    # METADATA
    # ------------------------
    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(default=dj_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    

class MerchantAPIKey(models.Model):
    """
    API key for SaaS access
    """

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="api_keys",
    )

    key = models.CharField(max_length=64, unique=True, db_index=True)

    name = models.CharField(max_length=100, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.merchant.name} API Key"
    
class MerchantSettings(models.Model):
    """
    Advanced configuration per merchant
    """

    merchant = models.OneToOneField(
        Merchant,
        on_delete=models.CASCADE,
        related_name="settings",
    )

    # Recovery tuning
    high_value_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=100
    )

    max_recovery_attempts = models.IntegerField(default=3)

    # Messaging preferences
    enable_whatsapp = models.BooleanField(default=True)
    enable_email = models.BooleanField(default=True)

    # Quiet hours override
    start_hour = models.IntegerField(default=8)
    end_hour = models.IntegerField(default=21)

    created_at = models.DateTimeField(auto_now_add=True)