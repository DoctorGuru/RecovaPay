from apps.recovery.links.models import RecoveryLinkClick


def mark_recovered(*, recovery, amount):
    """
    Mark recovery as successful + attribute source
    """

    # ------------------------
    # 1. CHECK IF CLICKED
    # ------------------------
    has_click = RecoveryLinkClick.objects.filter(
        link__recovery_id=recovery.id
    ).exists()

    recovery.status = "recovered"
    recovery.recovered_amount = amount
    recovery.save(update_fields=["status", "recovered_amount"])

    # ------------------------
    # 2. RETURN ATTRIBUTION DATA
    # ------------------------
    return {
        "recovered": True,
        "attributed": has_click,
    }