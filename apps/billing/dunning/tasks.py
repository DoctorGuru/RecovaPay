from celery import shared_task

from apps.billing.dunning.selectors import (
    get_overdue_invoices,
    get_expired_grace_invoices,
)

from apps.billing.dunning.services import (
    retry_invoice_payment,
    suspend_merchant_for_nonpayment,
)


@shared_task
def process_failed_invoices():

    overdue = get_overdue_invoices()

    for invoice in overdue:
        retry_invoice_payment(invoice)

    expired = get_expired_grace_invoices()

    for invoice in expired:
        suspend_merchant_for_nonpayment(
            invoice.merchant
        )