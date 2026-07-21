from django.db import models


class MessageStatus(models.TextChoices):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class MessageChannel(models.TextChoices):
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class MessageLog(models.Model):
    merchant_id = models.UUIDField(db_index=True)
    recovery_id = models.UUIDField(db_index=True)

    channel = models.CharField(max_length=20, choices=MessageChannel.choices)

    to_email = models.EmailField(null=True, blank=True)
    to_phone = models.CharField(max_length=20, null=True, blank=True)

    template = models.CharField(max_length=100)
    rendered_content = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=MessageStatus.choices,
        default=MessageStatus.PENDING,
    )

    provider = models.CharField(max_length=50, null=True, blank=True)
    provider_message_id = models.CharField(max_length=255, null=True, blank=True)
    attempt_number = models.IntegerField(default=1,db_index=True,)
    error = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    local_send_hour = models.IntegerField(null=True,blank=True,)

    local_send_weekday = models.IntegerField(null=True,blank=True,)

    class Meta:
        indexes = [
            models.Index(
                fields=[
                    "merchant_id",
                    "recovery_id",
                ]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "recovery_id",
                    "attempt_number",
                    "channel",
                ],
                name="uniq_recovery_attempt_channel",
            ),
        ]