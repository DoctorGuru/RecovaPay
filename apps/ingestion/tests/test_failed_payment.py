import pytest

from tests.factories.merchant_factory import MerchantFactory
from apps.ingestion.services import process_payment_failure


@pytest.mark.django_db
def test_process_failed_payment(mocker):
    merchant = MerchantFactory()

    payload = {
        "id": "txn_123",
        "financial_status": "failed",
        "email": "customer@example.com",
        "amount": 1000,
    }

    mocked = mocker.patch(
    "apps.ingestion.services.handle_failed_payment"
    )

    process_payment_failure(
        platform="shopify",
        merchant=merchant,
        payload=payload,
    )

    assert mocked.called