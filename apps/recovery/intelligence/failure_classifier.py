INSUFFICIENT_FUNDS = {
    "insufficient_funds",
    "not_enough_balance",
    "low_balance",
}

EXPIRED_CARD = {
    "expired_card",
    "card_expired",
}

SOFT_DECLINE = {
    "do_not_honor",
    "issuer_declined",
    "temporary_processing_error",
    "processing_error",
}


def classify_failure(reason):
    reason = (reason or "").lower()

    if reason in INSUFFICIENT_FUNDS:
        return "insufficient_funds"

    if reason in EXPIRED_CARD:
        return "expired_card"

    if reason in SOFT_DECLINE:
        return "soft_decline"

    return "generic"