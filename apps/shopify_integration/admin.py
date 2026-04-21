from django.contrib import admin
from apps.shopify_integration.models import ShopifyStore, ShopifyWebhookEvent


@admin.register(ShopifyStore)
class ShopifyStoreAdmin(admin.ModelAdmin):
    list_display = ("shop_domain", "merchant", "is_active")
    search_fields = ("shop_domain",)


@admin.register(ShopifyWebhookEvent)
class ShopifyWebhookEventAdmin(admin.ModelAdmin):
    list_display = ("topic", "shop_domain", "processed_at", "created_at")
    readonly_fields = ("payload", "error")

@admin.action(description="Replay webhook")
def replay_event(modeladmin, request, queryset):
    from apps.shopify_integration.views import HANDLERS

    for event in queryset:
        handler = HANDLERS.get(event.topic)
        if handler:
            handler(event.payload, event.shop_domain, event.webhook_id)


