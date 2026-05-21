from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
import pytz

from apps.recovery.selectors import get_link_stats, get_contact_channels
from apps.recovery.bandit import (
    choose_template_bandit,
    choose_channel_bandit,
)


START_HOUR = 8   # 8 AM
END_HOUR = 21    # 9 PM


# ------------------------
# TIMEZONE HANDLING
# ------------------------
def get_local_time(merchant):
    try:
        tz = pytz.timezone(merchant.timezone or "UTC")
    except Exception:
        tz = pytz.UTC
    return timezone.now().astimezone(tz)


def adjust_delay_to_business_hours(base_delay, merchant):
    """
    Ensures final send time falls within business hours
    """
    now_local = get_local_time(merchant)
    target_time = now_local + base_delay

    # Before business hours → move to same day START_HOUR
    if target_time.hour < START_HOUR:
        adjusted_time = target_time.replace(
            hour=START_HOUR, minute=0, second=0, microsecond=0
        )
        return adjusted_time - now_local

    # After business hours → move to next day START_HOUR
    if target_time.hour >= END_HOUR:
        next_day = target_time + timedelta(days=1)
        adjusted_time = next_day.replace(
            hour=START_HOUR, minute=0, second=0, microsecond=0
        )
        return adjusted_time - now_local

    return base_delay


# ------------------------
# MAIN STRATEGY
# ------------------------
def build_strategy(recovery):
    attempt = recovery.attempt_count or 0
    amount = recovery.amount or Decimal("0.00")
    reason = recovery.failure_reason or ""
    merchant = recovery.merchant

    stats = get_link_stats(recovery.id) or {}
    contacts = get_contact_channels(recovery.order_id) or {}

    # ------------------------
    # CHANNEL AVAILABILITY
    # ------------------------
    available_channels = []

    if contacts.get("has_phone"):
        available_channels.append("whatsapp")

    if contacts.get("has_email"):
        available_channels.append("email")

    if not available_channels:
        return {"should_retry": False}

    # ------------------------
    # HIGH VALUE LOGIC
    # ------------------------
    high_value = amount > Decimal("100")

    # ------------------------
    # CLICK-BASED BEHAVIOR
    # ------------------------
    if stats.get("has_click"):
        channel = (
            "whatsapp"
            if "whatsapp" in available_channels
            else available_channels[0]
        )

        return {
            "should_retry": True,
            "delay": adjust_delay_to_business_hours(
                timedelta(hours=2),
                merchant,
            ),
            "channel": channel,
            "template": "urgent_retry_v1",
        }

    # ------------------------
    # FAILURE REASON LOGIC
    # ------------------------
    if reason == "insufficient_funds":
        base_delay = timedelta(hours=24)
        templates = ["insufficient_funds_v1", "insufficient_funds_v2"]

    elif reason == "expired_card":
        return {"should_retry": False}

    else:
        base_delay = timedelta(hours=6)
        templates = ["generic_v1", "generic_v2"]

    # ------------------------
    # TEMPLATE SELECTION
    # ------------------------
    template = choose_template_bandit(
        merchant,
        recovery.id,
        templates,
    )

    # ------------------------
    # CHANNEL SELECTION
    # ------------------------
    if attempt == 0:
        channel = choose_channel_bandit(
            merchant,
            available_channels,
        )

    elif attempt == 1:
        if len(available_channels) > 1:
            best_channel = choose_channel_bandit(
                merchant,
                available_channels,
            )

            channel = next(
                (ch for ch in available_channels if ch != best_channel),
                best_channel,
            )
        else:
            channel = available_channels[0]

    else:
        channel = choose_channel_bandit(
            merchant,
            available_channels,
        )

    # ------------------------
    # TIME ADJUSTMENT
    # ------------------------
    delay = adjust_delay_to_business_hours(
        base_delay,
        merchant,
    )

    # ------------------------
    # HIGH VALUE BOOST
    # ------------------------
    if high_value:
        delay = timedelta(seconds=delay.total_seconds() / 2)

        if "whatsapp" in available_channels:
            channel = "whatsapp"

    return {
        "should_retry": True,
        "delay": delay,
        "channel": channel,
        "template": template,
    }