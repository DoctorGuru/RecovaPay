from typing import Callable, Dict, List

EVENT_HANDLERS: Dict[str, List[Callable]] = {}


def register(event_type: str):
    def decorator(func: Callable):
        if event_type not in EVENT_HANDLERS:
            EVENT_HANDLERS[event_type] = []

        EVENT_HANDLERS[event_type].append(func)
        return func

    return decorator


def get_handlers(event_type: str):
    return EVENT_HANDLERS.get(event_type, [])