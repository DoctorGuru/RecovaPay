from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404

from apps.merchants.models import Merchant
from apps.billing.models import SubscriptionPlan
from django.http import HttpResponseRedirect
from django.views.decorators.csrf import csrf_exempt

from apps.shopify_integration.services.billing import create_recurring_charge
from apps.shopify_integration.services.billing import activate_recurring_charge



@require_POST
def select_plan(request):
    merchant_id = request.POST.get("merchant_id")
    plan_id = request.POST.get("plan_id")

    merchant = get_object_or_404(Merchant, id=merchant_id)
    plan = get_object_or_404(SubscriptionPlan, id=plan_id)

    merchant.subscription_plan = plan
    merchant.subscription_active = False
    merchant.save(update_fields=["subscription_plan", "subscription_active"])

    # ---------------- USAGE PLAN ----------------
    if plan.plan_type == "usage":
        return JsonResponse({
            "status": "success",
            "message": "Usage plan activated",
        })

    # ---------------- SUBSCRIPTION PLAN ----------------
    result = create_recurring_charge(
        merchant=merchant,
        plan=plan,
    )

    return JsonResponse({
        "confirmation_url": result["confirmation_url"]
    })


@csrf_exempt
def confirm_subscription(request):
    charge_id = request.GET.get("charge_id")
    shop = request.GET.get("shop")

    merchant = Merchant.objects.get(shop_domain=shop)

    success = activate_recurring_charge(
        merchant=merchant,
        charge_id=charge_id,
    )

    if not success:
        return HttpResponseRedirect("/billing/failed")

    return HttpResponseRedirect("/dashboard")