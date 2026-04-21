from django.utils import timezone
import pytz

from apps.recovery.models import RecoveryAttemptLog
from apps.analytics.models import RecoveryEvent


# ---------------------------------------------------
# QUIET HOURS
# ---------------------------------------------------

def is_within_quiet_hours(merchant) -> bool:
    """
    Returns True if current time is within merchant quiet hours.
    """

    if not merchant.quiet_hours_start or not merchant.quiet_hours_end:
        return False

    tz = pytz.timezone(merchant.timezone or "UTC")
    local_time = timezone.now().astimezone(tz).time()

    start = merchant.quiet_hours_start
    end = merchant.quiet_hours_end

    if start < end:
        return start <= local_time <= end

    # Overnight window (e.g. 22:00 → 08:00)
    return local_time >= start or local_time <= end


# ---------------------------------------------------
# DAILY LIMIT
# ---------------------------------------------------

def exceeded_daily_limit(*, merchant, customer_identifier) -> bool:
    """
    Prevents over-messaging a customer.
    """

    if not customer_identifier:
        return True  # hard stop

    today = timezone.now().date()

    sent_today = RecoveryAttemptLog.objects.filter(
        merchant=merchant,
        customer_identifier=customer_identifier,
        sent_at__date=today,
    ).count()

    return sent_today >= merchant.max_messages_per_customer_per_day


# ---------------------------------------------------
# ALREADY RECOVERED
# ---------------------------------------------------

def already_recovered(*, merchant, entity_id) -> bool:
    """
    Stops recovery if already converted.
    """

    return RecoveryEvent.objects.filter(
        merchant=merchant,
        entity_id=str(entity_id),
        recovered=True,
    ).exists()


# ---------------------------------------------------
# MASTER GUARD
# ---------------------------------------------------

def should_send_recovery(*, attempt) -> bool:
    """
    Central decision point before sending any recovery message.
    """

    merchant = attempt.merchant

    # 1. Already sent (idempotency safety)
    if attempt.status != "scheduled":
        return False
    
    # 2. Already recovered
    if already_recovered(
        merchant=merchant,
        entity_id=attempt.entity_id,
    ):
        return False

    # 3. Quiet hours
    if is_within_quiet_hours(merchant):
        return False

    # 4. Daily limit
    if exceeded_daily_limit(
        merchant=merchant,
        customer_identifier=attempt.customer_identifier,
    ):
        return False

    return True