from typing import Callable, Dict, List
import logging

from shared.events import CanonicalEvent

logger = logging.getLogger(__name__)


class EventBus:
    """
    Production-grade in-process event bus.

    NOTE:
    - This is NOT a message broker
    - It is a deterministic dispatcher layer
    - Can later be replaced with Kafka/Celery/Redis Streams
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable[[CanonicalEvent], None]):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []

        self._subscribers[event_type].append(handler)

        logger.info(
            f"Event handler registered: {handler.__name__} -> {event_type}"
        )

    def publish(self, event: CanonicalEvent):
        handlers = self._subscribers.get(event.event_type, [])

        if not handlers:
            logger.warning(
                f"No handlers for event_type={event.event_type} "
                f"event_id={event.event_id}"
            )
            return

        for handler in handlers:
            try:
                handler(event)

            except Exception as exc:
                # CRITICAL: never break event pipeline
                logger.exception(
                    "Event handler failed",
                    extra={
                        "handler": handler.__name__,
                        "event_type": event.event_type,
                        "event_id": event.event_id,
                        "error": str(exc),
                    },
                )


# singleton (safe for Django)
event_bus = EventBus()