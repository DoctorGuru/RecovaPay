from django.db import models
from apps.merchants.models import Merchant


class RecoveryAttemptLog(models.Model):
    """
    Operational log for recovery attempts.
    Designed for idempotency, observability, and safe retries.
    """

    # ---------------------------------------------------
    # CORE RELATIONSHIP
    # ---------------------------------------------------

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="recovery_logs"
    )

    entity_type = models.CharField(
        max_length=30,
        choices=(
            ("abandoned_cart", "Abandoned Cart"),
            ("failed_payment", "Failed Payment"),
        ),
    )

    entity_id = models.CharField(max_length=100)

    customer_identifier = models.CharField(max_length=255)

    # ---------------------------------------------------
    # CHANNEL
    # ---------------------------------------------------

    channel = models.CharField(
        max_length=20,
        choices=(
            ("sms", "SMS"),
            ("whatsapp", "WhatsApp"),
            ("email", "Email"),
        ),
    )

    # ---------------------------------------------------
    # STATE MACHINE (Single source of truth)
    # ---------------------------------------------------

    status = models.CharField(
        max_length=20,
        choices=[
            ("scheduled", "Scheduled"),
            ("processing", "Processing"),
            ("delivered", "Delivered"),
            ("failed", "Failed"),
            ("cancelled", "Cancelled"),
        ],
        default="scheduled",
    )

    # ---------------------------------------------------
    # ATTEMPT CONTROL
    # ---------------------------------------------------

    attempt_number = models.PositiveIntegerField()

    retry_count = models.PositiveIntegerField(default=0)

    # ---------------------------------------------------
    # TIMESTAMPS
    # ---------------------------------------------------

    scheduled_at = models.DateTimeField(db_index=True)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    # ---------------------------------------------------
    # RESULT DATA
    # ---------------------------------------------------

    delivered = models.BooleanField(default=False)  # keep (fast filtering)
    cost = models.DecimalField(max_digits=10, decimal_places=4, default=0)

    provider_response = models.JSONField(null=True, blank=True)

    # ---------------------------------------------------
    # METADATA
    # ---------------------------------------------------

    created_at = models.DateTimeField(auto_now_add=True)

    # ---------------------------------------------------
    # CONSTRAINTS (VERY IMPORTANT)
    # ---------------------------------------------------

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["merchant", "entity_type", "entity_id", "attempt_number"],
                name="unique_recovery_attempt_per_step"
            )
        ]

        indexes = [
            models.Index(fields=["merchant", "status"]),
            models.Index(fields=["merchant", "scheduled_at"]),
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["status", "scheduled_at"]),  # 🔥 worker queries
        ]

    def __str__(self):
        return f"{self.merchant_id} | {self.entity_type} | {self.channel} | attempt {self.attempt_number}"
    
