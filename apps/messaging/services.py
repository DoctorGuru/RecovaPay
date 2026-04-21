from decimal import Decimal

from apps.messaging.providers.sms import send_sms
from apps.messaging.providers.whatsapp import send_whatsapp
from apps.messaging.providers.email import send_email
from apps.analytics.selectors import get_channel_performance


def send_message(*, channel: str, recipient: str, message: str) -> dict:
    """
    Unified messaging interface.

    Returns:
    {
        "delivered": bool,
        "cost": Decimal,
        "provider_response": dict
    }
    """

    if not recipient:
        return {
            "delivered": False,
            "cost": Decimal("0"),
            "provider_response": {"error": "Missing recipient"},
        }

    try:
        if channel == "sms":
            delivered, cost, meta = send_sms(recipient, message)

        elif channel == "whatsapp":
            delivered, cost, meta = send_whatsapp(recipient, message)

        elif channel == "email":
            delivered, cost, meta = send_email(recipient, message)

        else:
            raise ValueError(f"Unsupported channel: {channel}")

        return {
            "delivered": delivered,
            "cost": cost,
            "provider_response": meta,
        }

    except Exception as exc:
        return {
            "delivered": False,
            "cost": Decimal("0"),
            "provider_response": {"error": str(exc)},
        }
    
def select_best_channel(*, merchant, entity_type, fallback):
    """
    Selects best channel based on recent performance.
    """

    performance = get_channel_performance(merchant, entity_type)

    if not performance:
        return fallback

    # Pick highest conversion rate
    best_channel = max(
        performance.items(),
        key=lambda x: x[1]["conversion_rate"]
    )[0]

    return best_channel

def get_fallback_channels(primary_channel: str):
    """
    Defines fallback order per channel.
    """

    fallback_map = {
        "whatsapp": ["sms", "email"],
        "sms": ["whatsapp", "email"],
        "email": ["sms", "whatsapp"],
    }

    return fallback_map.get(primary_channel, [])