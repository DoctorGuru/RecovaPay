from django.db import models
import uuid

class RecoveryStatus(models.TextChoices):
    PENDING = "pending"
    ACTIVE = "active"
    RECOVERED = "recovered"
    FAILED = "failed"


class Recovery(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    source_name = models.CharField(max_length=50,db_index=True,default="unknown",)
    merchant = models.ForeignKey("merchants.Merchant", on_delete=models.CASCADE, related_name="recoveries",)
    order_id = models.CharField(max_length=255)

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10)
    failure_reason = models.CharField(max_length=50)

    status = models.CharField(
        max_length=20,
        choices=RecoveryStatus.choices,
        default=RecoveryStatus.PENDING,
    )

    email = models.EmailField(blank=True, null=True,)
    phone = models.CharField(max_length=20, blank=True, null=True,)
    
    attempt_count = models.IntegerField(default=0)
    max_attempts = models.IntegerField(default=5)

    last_attempt_at = models.DateTimeField(null=True, blank=True)
    next_attempt_at = models.DateTimeField(null=True, blank=True)

    amount_recovered = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,)
    recovered_at = models.DateTimeField(null=True, blank=True)
    external_payment_id = models.CharField(max_length=255, unique=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    timezone = models.CharField(max_length=50, default="UTC")

    priority = models.IntegerField(default=0)
    last_channel = models.CharField(max_length=20, null=True, blank=True)
    last_template = models.CharField(max_length=100, null=True, blank=True)
    used_templates = models.JSONField(default=list, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["merchant_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["order_id"]),
        ]


class RecoveryAttempt(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)
    recovery = models.ForeignKey(Recovery, on_delete=models.CASCADE, related_name="attempts",)

    attempt_number = models.IntegerField()

    channel = models.CharField(max_length=20)  # email, whatsapp, sms
    template = models.CharField(max_length=100)

    status = models.CharField(max_length=20)  # sent, failed

    provider_response = models.JSONField(null=True, blank=True)

    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["recovery", "attempt_number"]),
        ]


class BanditConfig(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4,editable=False,)
    merchant = models.OneToOneField("merchants.Merchant", on_delete=models.CASCADE, 
    related_name="bandit_config",)
    
    exploration_rate = models.FloatField(default=0.2)  # 20%

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)