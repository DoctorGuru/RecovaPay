from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.merchants.models import Merchant, MerchantSettings


@receiver(post_save, sender=Merchant)
def create_merchant_settings(sender, instance, created, **kwargs):
    if created:
        MerchantSettings.objects.create(merchant=instance)