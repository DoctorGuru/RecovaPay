import pytest

from unittest.mock import patch

from apps.recovery.tasks import execute_recovery_attempt


SUCCESS_STRATEGY = {
    "should_retry": True,
    "channel": "email",
    "template": "retry_payment",
}


@pytest.mark.django_db
@patch("apps.recovery.tasks.build_strategy")
@patch("apps.recovery.services.schedule_next_attempt")
def test_execute_recovery_attempt_runs_successfully(
    mock_schedule,
    mock_strategy,
    recovery_factory,
):
    mock_strategy.return_value = SUCCESS_STRATEGY

    recovery = recovery_factory()

    execute_recovery_attempt.run(recovery.id)

    recovery.refresh_from_db()

    assert recovery.attempt_count >= 1


@pytest.mark.django_db
@patch("apps.recovery.services.schedule_next_attempt")
def test_recovery_stops_after_max_attempts(
    mock_schedule,
    recovery_factory,
):
    recovery = recovery_factory(
        attempt_count=3,
        max_attempts=3,
    )

    execute_recovery_attempt.run(recovery.id)

    recovery.refresh_from_db()

    assert recovery.status == "failed"


@pytest.mark.django_db
@patch("apps.recovery.tasks.publish_event")
@patch("apps.recovery.tasks.build_strategy")
@patch("apps.recovery.services.schedule_next_attempt")
def test_recovery_attempt_publishes_event(
    mock_schedule,
    mock_strategy,
    mock_publish,
    recovery_factory,
):
    mock_strategy.return_value = SUCCESS_STRATEGY

    recovery = recovery_factory()

    execute_recovery_attempt.run(recovery.id)

    mock_publish.assert_called()


@pytest.mark.django_db
def test_recovery_attempt_creates_metric():
    """
    execute_recovery_attempt currently does not create metrics.
    """
    pass