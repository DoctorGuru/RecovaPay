from django.utils import timezone

def can_attempt_recovery(order, attempt):
    """
    Central recovery rules engine
    Returns (bool, reason)
    """

    # 1. Order already paid
    if order.payment_status == "PAID":
        return False, "Order already paid"

    # 2. Attempt already executed
    if attempt["status"] != "PENDING":
        return False, "Attempt already processed"

    # 3. Customer contact missing
    if not order.customer_email and not order.customer_phone:
        return False, "No contact method available"

    # 4. Attempt scheduled in future
    scheduled_at = timezone.datetime.fromisoformat(attempt["scheduled_at"])
    if scheduled_at > timezone.now():
        return False, "Attempt not due yet"

    return True, "Eligible"
