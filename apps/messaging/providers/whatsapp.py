from decimal import Decimal
import logging
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def send_whatsapp(*, recipient: str, context: dict) -> dict:
    try:
        template = f"recovery/{context['type']}_whatsapp.txt"

        message = render_to_string(template, context)

        logger.info(f"[WhatsApp] Sending to {recipient}: {message}")

        return {
            "delivered": True,
            "cost": Decimal("0.03"),
            "external_id": None,
            "error": None,
        }

    except Exception as e:
        logger.exception("WhatsApp failed")

        return {
            "delivered": False,
            "cost": Decimal("0"),
            "external_id": None,
            "error": str(e),
        }