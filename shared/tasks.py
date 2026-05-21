from celery import shared_task
from django.db import transaction
import logging

from shared.event_registry import get_handlers

logger = logging.getLogger(__name__)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 5})
def process_event(self, event: dict):
    event_type = event.get("event_type")

    if not event_type:
        raise ValueError("Event missing event_type")

    handlers = get_handlers(event_type)

    if not handlers:
        logger.warning(f"No handlers for event: {event_type}")
        return

    for handler in handlers:
        try:
            # isolate each handler
            with transaction.atomic():
                handler(event)

        except Exception as e:
            logger.exception(
                f"Handler failed for {event_type}: {handler.__name__}"
            )
            raise