from django.core.mail import send_mail
from django.conf import settings

from apps.messaging.providers.base import BaseProvider


class EmailProvider(BaseProvider):

    def send(self, *, to, content: str, metadata: dict) -> dict:
        try:
            send_mail(
                subject=metadata.get("subject", "Payment Issue"),
                message=content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to],
                fail_silently=False,
            )

            return {
                "success": True,
                "provider_message_id": None,
                "error": None,
            }

        except Exception as e:
            return {
                "success": False,
                "provider_message_id": None,
                "error": str(e),
            }