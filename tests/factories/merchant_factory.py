import factory

from apps.merchants.models import Merchant


class MerchantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Merchant

    name = factory.Faker("company")
    email = factory.Faker("email")
    is_active = True