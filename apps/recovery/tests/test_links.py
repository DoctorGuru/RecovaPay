import pytest

from apps.recovery.links.services import generate_recovery_link
from apps.recovery.models import Recovery
from tests.factories.merchant_factory import MerchantFactory


@pytest.mark.django_db
def test_create_recovery_link():
    merchant = MerchantFactory()

    recovery = Recovery.objects.create(
        merchant=merchant,
        amount=100,
        currency="USD",
        status="pending",
    )

    link = generate_recovery_link(
        recovery_id=recovery.id,
        merchant_id=merchant.id,
        channel="email",
    )

    assert link is not None
    assert isinstance(link, str)

    assert "/r/" in link