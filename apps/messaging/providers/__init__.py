from apps.messaging.providers.email import EmailProvider
from apps.messaging.providers.whatsapp import WhatsAppProvider

PROVIDERS = {
    "email": EmailProvider(),
    "whatsapp": WhatsAppProvider(),
}