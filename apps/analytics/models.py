from django.db import models


class RecoveryMetric(models.Model):
    """
    Event-based analytics table.

    Each row = one event in recovery lifecycle.
    """

    # Core identifiers
    merchant_id = models.UUIDField(db_index=True)
    recovery_id = models.UUIDField(db_index=True)

    # Event classification
    event_type = models.CharField(
        max_length=50,
        db_index=True,
        help_text="e.g. recovery.created, recovery.attempted, recovery.succeeded",
    )

    # Optional dimensions
    channel = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        help_text="whatsapp, email",
    )

    failure_reason = models.CharField(
        max_length=50,
        null=True,
        blank=True,
    )

    # Monetary value
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    # Metadata (future-proofing)
    metadata = models.JSONField(null=True, blank=True)

    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["merchant_id", "event_type"]),
            models.Index(fields=["merchant_id", "created_at"]),
        ]

    def __str__(self):
        return f"{self.event_type} | merchant={self.merchant_id} | recovery={self.recovery_id}"
    


class RecoveryOutcome(models.Model):
    """
    Ground truth for success attribution
    """

    merchant_id = models.UUIDField(db_index=True)
    
    recovery = models.OneToOneField(
        "recovery.Recovery",
        on_delete=models.CASCADE,
        related_name="outcome",
    )
    recovery_latency_minutes = models.IntegerField(null=True,blank=True,)
    message_id = models.UUIDField(null=True)

    channel = models.CharField(max_length=50)
    template = models.CharField(max_length=100)

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    created_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["merchant_id", "channel"]),
            models.Index(fields=["merchant_id", "template"]),
        ]


class SendTimePerformance(models.Model):

    merchant_id = models.UUIDField(
        db_index=True
    )

    hour = models.IntegerField()

    weekday = models.IntegerField()

    sends = models.IntegerField(
        default=0
    )

    recoveries = models.IntegerField(
        default=0
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        unique_together = (
            "merchant_id",
            "hour",
            "weekday",
        )