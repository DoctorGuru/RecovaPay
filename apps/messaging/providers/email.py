from decimal import Decimal
from django.template.loader import render_to_string

def send_email(*, recipient: str, context: dict) -> dict:
    try:
        template = f"recovery/{context['type']}_email.txt"

        body = render_to_string(template, context)

        return {
            "delivered": True,
            "cost": Decimal("0.001"),
            "external_id": None,
            "error": None,
        }

    except Exception as e:
        return {
            "delivered": False,
            "cost": Decimal("0"),
            "external_id": None,
            "error": str(e),
        }