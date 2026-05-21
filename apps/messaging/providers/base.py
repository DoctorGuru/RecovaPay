from abc import ABC, abstractmethod


class BaseProvider(ABC):

    @abstractmethod
    def send(self, *, to, content: str, metadata: dict) -> dict:
        """
        Returns:
        {
            "success": bool,
            "provider_message_id": str,
            "error": str | None
        }
        """
        pass