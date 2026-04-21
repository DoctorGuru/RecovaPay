import pytest
from apps.recovery.flows import _get_entity
from apps.orders.models import Order

@pytest.mark.django_db
def test_get_entity_failed_payment():
    # Create test order
    order = Order.objects.create(
        id=1,
        email="test@test.com"
    )

    # Fake attempt object
    class Attempt:
        entity_type = "failed_payment"
        entity_id = "1"

    attempt = Attempt()

    result = _get_entity(attempt)

    assert result == order