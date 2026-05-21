from django.db import models
from django.utils import timezone


class IngestionEvent(models.Model):
    """
    Raw ingestion tracking (idempotency + observability)
    """

    external_id = models.CharField(max_length=255)
    source_name = models.CharField(max_length=50)

    merchant = models.ForeignKey(
        "merchants.Merchant",
        on_delete=models.CASCADE,
    )

    event_type = models.CharField(max_length=50)  # payment_failed

    payload = models.JSONField()

    processed = models.BooleanField(default=False)
    error = models.TextField(blank=True)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("external_id", "source_name")
        indexes = [
            models.Index(fields=["merchant", "created_at"]),
        ]