from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import logging

from apps.analytics.models import RecoveryEvent
from apps.billing.services import bill_recovery_event

logger = logging.getLogger(__name__)

ATTRIBUTION_WINDOW = timedelta(days=7)


def mark_entity_recovered(*, entity, amount, entity_type):
    now = timezone.now()
    window_start = now - ATTRIBUTION_WINDOW

    with transaction.atomic():
        event = (
            RecoveryEvent.objects
            .select_for_update()
            .filter(
                merchant=entity.merchant,
                entity_id=str(entity.pk),
                entity_type=entity_type,
                recovered=False,
                occurred_at__gte=window_start,
            )
            .order_by("occurred_at")
            .first()
        )

        if not event:
            logger.info(
                "No attribution match",
                extra={
                    "entity_id": entity.pk,
                    "entity_type": entity_type,
                }
            )
            return None

        event.recovered = True
        event.recovered_amount = Decimal(str(amount))
        event.recovered_at = now

        event.save(update_fields=[
            "recovered",
            "recovered_amount",
            "recovered_at",
        ])

        bill_recovery_event(event)

        return event


def log_recovery_event(
    *,
    merchant,
    entity_type,
    entity_id,
    channel,
    occurred_at=None,
    delivered=False,
    message_cost=0,
):
    return RecoveryEvent.objects.create(
        merchant=merchant,
        entity_type=entity_type,
        entity_id=str(entity_id),
        channel=channel,
        delivered=delivered,
        occurred_at=occurred_at or timezone.now(),
        message_cost=Decimal(str(message_cost)),
    )