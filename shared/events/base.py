from abc import ABC, abstractmethod
from typing import Dict, Any
from dataclasses import dataclass
from uuid import uuid4
from datetime import datetime


class BaseEvent(ABC):
    event_type: str = None

    @classmethod
    @abstractmethod
    def build(cls, **kwargs) -> Dict[str, Any]:
        pass

    @classmethod
    def validate(cls, event: Dict[str, Any]) -> None:
        if not isinstance(event, dict):
            raise ValueError("Event must be a dict")

        if "event_type" not in event:
            raise ValueError("Missing event_type")

        if "payload" not in event:
            raise ValueError("Missing payload")

        if event["event_type"] != cls.event_type:
            raise ValueError(
                f"Invalid event_type: {event['event_type']}, expected {cls.event_type}"
            )

        if not isinstance(event["payload"], dict):
            raise ValueError("Payload must be a dict")

@dataclass
class CanonicalEvent:
    event_type: str
    payload: dict

    event_id: str = str(uuid4())
    created_at: str = str(datetime.utcnow())