import factory

from apps.billing.models import BillingRecord


class BillingRecordFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = BillingRecord

    merchant = factory.SubFactory(
        "tests.factories.merchant_factory.MerchantFactory"
    )

    amount = 100
    currency = "USD"
    email = factory.Faker("email")

    provider = "shopify"
    region = "US"

    provider_reference = factory.Faker("uuid4")

    status = "pending"