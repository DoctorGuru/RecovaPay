from django.utils import timezone

from apps.billing.models import (
    Invoice,
    InvoiceStatus,
)


def get_overdue_invoices():

    return Invoice.objects.filter(
        status=InvoiceStatus.FAILED,
        grace_period_ends_at__gt=timezone.now(),
    )


def get_expired_grace_invoices():

    return Invoice.objects.filter(
        status=InvoiceStatus.FAILED,
        grace_period_ends_at__lte=timezone.now(),
    )