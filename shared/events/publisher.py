from shared.events.base import CanonicalEvent
from shared.tasks import process_event


def publish_event(event_type: str, payload: dict):
    event = CanonicalEvent(
        event_type=event_type,
        payload=payload,
    )

    process_event.delay({
    "event_type": event.event_type,
    "payload": event.payload,
})