from celery import shared_task
from apps.recovery.models import RecoveryAttemptLog

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=60,
    retry_kwargs={"max_retries": 5},
)
def send_recovery_message_task(self, attempt_id):
    from apps.recovery.flows import execute_recovery_attempt

    try:
        attempt = RecoveryAttemptLog.objects.get(id=attempt_id)
    except RecoveryAttemptLog.DoesNotExist:
        return

    execute_recovery_attempt(attempt_id=attempt.id)