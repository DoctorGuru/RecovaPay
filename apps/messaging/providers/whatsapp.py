from apps.messaging.providers.base import BaseProvider


class WhatsAppProvider(BaseProvider):

    def send(self, *, to, content: str, metadata: dict) -> dict:
        """
        Replace with real provider (Twilio / Meta / Termii)
        """
        try:
            # simulate send
            return {
                "success": True,
                "provider_message_id": "mock-wa-id",
                "error": None,
            }

        except Exception as e:
            return {
                "success": False,
                "provider_message_id": None,
                "error": str(e),
            }