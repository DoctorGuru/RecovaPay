from celery import shared_task

from apps.messaging.dispatcher import send_message
from apps.recovery.models import Recovery


@shared_task(bind=True, max_retries=3)
def send_recovery_message(self, recovery_id, channel, template, context):
    try:
        recovery = Recovery.objects.get(id=recovery_id)

        send_message(
            merchant_id=recovery.merchant_id,
            recovery=recovery,
            channel=channel,
            template=template,
            context=context,
        )

    except Exception as e:
        raise self.retry(exc=e, countdown=60)