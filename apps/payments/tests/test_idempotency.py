import pytest

from apps.ingestion.services import process_payment_failure
from apps.payments.models import Payment
from apps.recovery.models import Recovery
from tests.factories.merchant_factory import MerchantFactory


@pytest.mark.django_db
def test_failed_payment_is_idempotent():
    merchant = MerchantFactory()

    payload = {
        "id": "txn_duplicate_123",
        "financial_status": "failed",
        "email": "customer@example.com",
        "amount": "100.00",
        "currency": "USD",
    }

    # FIRST DELIVERY
    process_payment_failure(
        platform="shopify",
        merchant=merchant,
        payload=payload,
    )

    # DUPLICATE DELIVERY
    process_payment_failure(
        platform="shopify",
        merchant=merchant,
        payload=payload,
    )

    # Only ONE payment should exist
    assert Payment.objects.count() == 1

    # Only ONE recovery should exist
    assert Recovery.objects.count() == 1