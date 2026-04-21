from django.template.loader import render_to_string


def build_recovery_message(*, attempt, entity):
    """
    Builds recovery message content.

    Uses:
    - attempt.entity_type
    - attempt.channel
    """

    context = _build_context(attempt=attempt, entity=entity)

    template = _resolve_template(
        entity_type=attempt.entity_type,
        channel=attempt.channel,
    )

    return render_to_string(template, context)


# ---------------------------------------------------
# CONTEXT BUILDER
# ---------------------------------------------------

def _build_context(*, attempt, entity):
    """
    Standardized context for all templates.
    """

    context = {
        "attempt_number": attempt.attempt_number,
    }

    if attempt.entity_type == "failed_payment":
        context.update({
            "order_id": getattr(entity, "shopify_order_id", None),
            "payment_link": getattr(entity, "payment_link", None),
        })

    elif attempt.entity_type == "abandoned_cart":
        context.update({
            "checkout_url": getattr(entity, "checkout_url", None),
        })

    else:
        raise ValueError(f"Unknown entity type: {attempt.entity_type}")

    return context


# ---------------------------------------------------
# TEMPLATE RESOLUTION
# ---------------------------------------------------

def _resolve_template(*, entity_type, channel):
    """
    Resolves correct template dynamically.
    """

    return f"messaging/recovery/{entity_type}_{channel}.txt"