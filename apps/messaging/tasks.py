import logging

from celery import shared_task

from apps.messaging.dispatcher import send_message
from apps.recovery.models import Recovery

from shared.events.publisher import publish_event


logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    autoretry_for=(),
)
def send_recovery_message(
    self,
    recovery_id,
    channel,
    template,
    context,
):
    """
    Sends a recovery message.

    Responsibilities:
    - fetch recovery
    - dispatch message
    - publish delivery events
    - retry transient failures
    """

    try:

        recovery = Recovery.objects.get(
            id=recovery_id
        )

    except Recovery.DoesNotExist:

        logger.warning(
            "messaging.recovery_not_found",
            extra={
                "recovery_id": str(recovery_id),
            },
        )

        return

    try:

        log = send_message(
            merchant_id=recovery.merchant_id,
            recovery=recovery,
            channel=channel,
            template=template,
            context=context,
        )

        publish_event(
            event_type="message.sent.v1",
            payload={
                "merchant_id": str(
                    recovery.merchant_id
                ),
                "recovery_id": str(
                    recovery.id
                ),
                "channel": channel,
                "template": template,
                "message_log_id": str(
                    log.id
                ),
            },
        )

        logger.info(
            "message.sent",
            extra={
                "recovery_id": str(
                    recovery.id
                ),
                "channel": channel,
                "template": template,
            },
        )

        return log.id

    except Exception as exc:

        logger.exception(
            "message.send_failed",
            extra={
                "recovery_id": str(
                    recovery.id
                ),
                "channel": channel,
                "template": template,
                "retry_count": self.request.retries,
            },
        )

        raise self.retry(
            exc=exc,
            countdown=(
                60
                * (2 ** self.request.retries)
            ),
        )