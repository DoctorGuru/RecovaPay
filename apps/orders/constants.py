from django.db import models


class PaymentStatus(models.TextChoices):
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    PENDING = "pending", "Pending"
    

class RecoveryStatus(models.TextChoices):
    NOT_ELIGIBLE = "not_eligible", "Not Eligible"
    IN_PROGRESS = "in_progress", "In Progress"
    RECOVERED = "recovered", "Recovered"
    LOST = "lost", "Lost"