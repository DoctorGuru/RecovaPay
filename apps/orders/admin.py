from django.contrib import admin
from .models import AbandonedCheckout, Order


@admin.register(AbandonedCheckout)
class AbandonedCheckoutAdmin(admin.ModelAdmin):
    list_display = (
        "shopify_checkout_id",
        "merchant",
        "total_amount",
        "abandoned_at",
        "is_recovered",
        "recovered_orders_count",  # ✅ FIXED
    )

    list_filter = (
        "is_recovered",
        "merchant",
    )

    search_fields = (
        "shopify_checkout_id",
        "customer_email",
        "customer_phone",
    )

    readonly_fields = (
        "created_at",
        "abandoned_at",
    )

    def recovered_orders_count(self, obj):
        return obj.recovered_orders.count()

    recovered_orders_count.short_description = "Recovered Orders"