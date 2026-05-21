import uuid

from django.db import models
from django.utils import timezone


class RecoveryLink(models.Model):
    """
    Secure recovery URL for abandoned/failed payments.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)

    recovery_id = models.UUIDField(db_index=True,)

    merchant_id = models.UUIDField(db_index=True,)

    token = models.CharField(max_length=128, unique=True, db_index=True,)

    channel = models.CharField(max_length=20,)

    # ------------------------
    # STATE
    # ------------------------

    is_active = models.BooleanField(default=True,)

    converted_at = models.DateTimeField(null=True, blank=True,)

    expires_at = models.DateTimeField(null=True, blank=True,)

    # ------------------------
    # ANALYTICS
    # ------------------------

    click_count = models.PositiveIntegerField(default=0,)

    metadata = models.JSONField(default=dict, blank=True,)

    created_at = models.DateTimeField(default=timezone.now,)

    class Meta:
        indexes = [
            models.Index(fields=["token"]),
            models.Index(fields=["merchant_id"]),
            models.Index(fields=["recovery_id"]),
            models.Index(fields=["channel"]),
        ]

    @property
    def is_expired(self):
        if not self.expires_at:
            return False

        return timezone.now() >= self.expires_at

    def __str__(self):
        return f"{self.channel}:{self.token[:8]}"
    

class RecoveryLinkClick(models.Model):
    """
    Tracks recovery-link click events.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,)

    link = models.ForeignKey(RecoveryLink, on_delete=models.CASCADE, related_name="clicks",)

    clicked_at = models.DateTimeField(auto_now_add=True,)

    ip_address = models.GenericIPAddressField(null=True, blank=True,)

    user_agent = models.TextField(null=True, blank=True,)

    referrer = models.TextField(null=True, blank=True,)

    metadata = models.JSONField(default=dict, blank=True,)

    class Meta:
        indexes = [
            models.Index(fields=["clicked_at"]),
        ]