from apps.billing.services import retry_payment


def retry_invoice(*, reference):

    return retry_payment(reference=reference)