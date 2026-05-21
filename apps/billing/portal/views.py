from django.http import JsonResponse
from django.views import View

from apps.analytics.api.auth import APIKeyAuthentication

from apps.billing.portal.selectors import (
    get_billing_records,
    get_subscription,
    get_usage_entries,
)

from apps.billing.portal.services import (
    retry_invoice,
)


# ==========================================
# BASE AUTH VIEW
# ==========================================
class BillingPortalBaseView(View):

    def dispatch(self, request, *args, **kwargs):

        merchant, error = (
            APIKeyAuthentication.authenticate(
                request
            )
        )

        if error:
            return error

        request.merchant = merchant

        return super().dispatch(
            request,
            *args,
            **kwargs,
        )


# ==========================================
# BILLING HISTORY
# ==========================================
class BillingHistoryAPI(
    BillingPortalBaseView
):

    def get(self, request):

        records = get_billing_records(
            request.merchant
        )

        data = []

        for record in records:

            data.append({
                "id": str(record.id),
                "amount": float(record.amount),
                "currency": record.currency,
                "status": record.status,
                "provider": record.provider,
                "payment_link": record.payment_link,
                "created_at": record.created_at.isoformat(),
                "paid_at": (
                    record.paid_at.isoformat()
                    if record.paid_at
                    else None
                ),
            })

        return JsonResponse({
            "results": data,
        })


# ==========================================
# SUBSCRIPTION INFO
# ==========================================
class SubscriptionDetailsAPI(
    BillingPortalBaseView
):

    def get(self, request):

        subscription = get_subscription(
            request.merchant
        )

        if not subscription:

            return JsonResponse({
                "subscription": None,
            })

        return JsonResponse({
            "subscription": {
                "status": subscription.status,
                "plan": subscription.plan.name,
                "billing_type": (
                    request.merchant.billing_type
                ),
                "started_at": (
                    subscription.started_at.isoformat()
                ),
                "next_billing_at": (
                    subscription.next_billing_at.isoformat()
                    if subscription.next_billing_at
                    else None
                ),
            }
        })


# ==========================================
# USAGE BILLING ENTRIES
# ==========================================
class UsageBillingAPI(
    BillingPortalBaseView
):

    def get(self, request):

        entries = get_usage_entries(
            request.merchant
        )

        data = []

        for entry in entries:

            data.append({
                "id": str(entry.id),
                "recovered_amount": float(
                    entry.recovered_amount
                ),
                "billed_amount": float(
                    entry.billed_amount
                ),
                "created_at": (
                    entry.created_at.isoformat()
                ),
            })

        return JsonResponse({
            "results": data,
        })


# ==========================================
# RETRY FAILED INVOICE
# ==========================================
class RetryInvoiceAPI(
    BillingPortalBaseView
):

    def post(self, request, reference):

        result = retry_invoice(
            reference=reference
        )

        return JsonResponse(result)