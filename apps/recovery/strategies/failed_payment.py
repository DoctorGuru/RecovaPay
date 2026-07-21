from datetime import timedelta
from decimal import Decimal

import pytz

from django.utils import timezone

from apps.recovery.context_builder import (
    build_recovery_context,
)

from apps.recovery.bandit import (
    choose_channel_bandit,
    choose_template_bandit,
)

from apps.recovery.intelligence.failure_classifier import (
    classify_failure,
)


START_HOUR = 8
END_HOUR = 21


def get_local_time(merchant):

    try:
        tz = pytz.timezone(
            merchant.timezone or "UTC"
        )
    except Exception:
        tz = pytz.UTC

    return timezone.now().astimezone(tz)


def adjust_delay_to_business_hours(
    base_delay,
    merchant,
):

    now_local = get_local_time(
        merchant
    )

    target_time = (
        now_local + base_delay
    )

    if target_time.hour < START_HOUR:

        adjusted = target_time.replace(
            hour=START_HOUR,
            minute=0,
            second=0,
            microsecond=0,
        )

        return adjusted - now_local

    if target_time.hour >= END_HOUR:

        adjusted = (
            target_time
            + timedelta(days=1)
        ).replace(
            hour=START_HOUR,
            minute=0,
            second=0,
            microsecond=0,
        )

        return adjusted - now_local

    return base_delay


def build_strategy(recovery):

    context = build_recovery_context(
        recovery
    )

    contacts = (
        context.metadata.get(
            "contact_channels",
            {},
        )
    )

    available_channels = []

    if contacts.get("has_phone"):
        available_channels.append(
            "whatsapp"
        )

    if contacts.get("has_email"):
        available_channels.append(
            "email"
        )

    if not available_channels:
        return {
            "should_retry": False,
        }

    # -------------------------
    # FAILURE CLASSIFICATION
    # -------------------------

    failure_type = classify_failure(
        context.failure_reason
    )

    # -------------------------
    # CLICK INTENT
    # -------------------------

    if context.has_click:

        preferred = (
            "whatsapp"
            if "whatsapp"
            in available_channels
            else available_channels[0]
        )

        return {
            "should_retry": True,
            "delay": adjust_delay_to_business_hours(
                timedelta(hours=2),
                recovery.merchant,
            ),
            "channel": preferred,
            "template": "urgent_retry_v1",
        }

    # -------------------------
    # FAILURE STRATEGY
    # -------------------------

    if failure_type == "expired_card":

        return {
            "should_retry": False,
        }

    elif failure_type == "insufficient_funds":

        base_delay = timedelta(
            hours=24
        )

        templates = [
            "insufficient_funds_v1",
            "insufficient_funds_v2",
        ]

    elif failure_type == "soft_decline":

        base_delay = timedelta(
            hours=6
        )

        templates = [
            "generic_v1",
            "generic_v2",
        ]

    else:

        base_delay = timedelta(
            hours=12
        )

        templates = [
            "generic_v1",
            "generic_v2",
        ]

    # -------------------------
    # TEMPLATE SELECTION
    # -------------------------

    template = (
        choose_template_bandit(
            merchant=recovery.merchant,
            recovery_id=recovery.id,
            candidates=templates,
        )
    )

    # -------------------------
    # CHANNEL SELECTION
    # -------------------------

    channel = (
        choose_channel_bandit(
            merchant=recovery.merchant,
            candidates=available_channels,
        )
    )

    # -------------------------
    # HIGH VALUE
    # -------------------------

    if context.amount >= Decimal(
        "500.00"
    ):

        base_delay = timedelta(
            seconds=max(
                1800,
                base_delay.total_seconds()
                / 2,
            )
        )

        if (
            "whatsapp"
            in available_channels
        ):
            channel = "whatsapp"

    delay = (
        adjust_delay_to_business_hours(
            base_delay,
            recovery.merchant,
        )
    )

    return {
        "should_retry": True,
        "delay": delay,
        "channel": channel,
        "template": template,
    }