import pytest

from apps.recovery.models import Recovery, RecoveryStatus
from tests.factories.billing_factory import BillingRecordFactory
from tests.factories.merchant_factory import MerchantFactory


@pytest.fixture
def recovery_factory():

    def create_recovery(**kwargs):
        merchant = kwargs.pop("merchant", MerchantFactory())

        return Recovery.objects.create(
            merchant=merchant,
            order_id=kwargs.pop("order_id", "ORD-123"),
            amount=kwargs.pop("amount", 100.00),
            currency=kwargs.pop("currency", "USD"),
            failure_reason=kwargs.pop("failure_reason", "card_declined"),
            external_payment_id=kwargs.pop(
                "external_payment_id",
                "ext-pay-123"
            ),

            status=kwargs.pop(
                "status",
                RecoveryStatus.ACTIVE
            ),

            attempt_count=kwargs.pop("attempt_count", 0),
            max_attempts=kwargs.pop("max_attempts", 3),

            email=kwargs.pop("email", "test@example.com"),

            **kwargs
        )

    return create_recovery