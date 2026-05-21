from django.contrib import admin
from .models import Merchant, MerchantAPIKey, MerchantSettings


@admin.register(Merchant)
class MerchantAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "is_active", "billing_type", "created_at")


@admin.register(MerchantAPIKey)
class MerchantAPIKeyAdmin(admin.ModelAdmin):
    list_display = ("merchant", "name", "is_active", "created_at")


@admin.register(MerchantSettings)
class MerchantSettingsAdmin(admin.ModelAdmin):
    list_display = ("merchant", "max_recovery_attempts")