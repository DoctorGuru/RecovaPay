import pytest

from tests.factories.merchant_factory import MerchantFactory
from apps.ingestion.services import process_payment_success


@pytest.mark.django_db

def test_process_payment_success(mocker):
    merchant = MerchantFactory()

    payload = {
        "id": "txn_123",
        "financial_status": "success",
    }

    mocked = mocker.patch(
    "apps.ingestion.services.handle_payment_success"
    )

    process_payment_success(
        platform="shopify",
        merchant=merchant,
        payload=payload,
    )

    assert mocked.called