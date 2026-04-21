from datetime import timedelta
from django.utils import timezone

from apps.orders.models import AbandonedCheckout


def mark_stale_checkouts_as_abandoned(cutoff_minutes=30):
    """
    Mark stale checkouts as abandoned.
    Recovery attempts are automatically scheduled
    via AbandonedCheckout.mark_abandoned().
    """
    cutoff = timezone.now() - timedelta(minutes=cutoff_minutes)

    stale_carts = AbandonedCheckout.objects.filter(
        abandoned_at__isnull=True,
        created_at__lte=cutoff,
        is_recovered=False,
    )

    for cart in stale_carts:
        cart.mark_abandoned()
