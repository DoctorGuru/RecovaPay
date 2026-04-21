from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from django.db import transaction, IntegrityError
from django.db.models import Sum

from apps.billing.models import BillingLedger
from apps.analytics.models import RecoveryEvent
from apps.billing.tasks import bill_merchant_usage_task
from apps.shopify_integration.services.billing import create_usage_charge


# -------------------------------------------------------
# PER-EVENT BILLING (USAGE ONLY)
# -------------------------------------------------------

@transaction.atomic
def bill_recovery_event(recovery_event: RecoveryEvent):
    """
    Creates a billing ledger entry for a recovered event.
    Fully idempotent and concurrency-safe.
    Only applies to USAGE-based plans.
    """

    if not recovery_event.recovered:
        return None

    merchant = recovery_event.merchant
    plan = merchant.subscription_plan

    if not plan:
        return None

    # ❌ Subscription plan → skip usage billing
    if plan.plan_type == "subscription":
        return None

    rate = plan.usage_fee_percent or Decimal("0")

    billed_amount = (
        recovery_event.recovered_amount *
        (rate / Decimal("100"))
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    try:
        entry = BillingLedger.objects.create(
            merchant=merchant,
            recovery_event=recovery_event,
            recovered_amount=recovery_event.recovered_amount,
            billing_rate=rate,
            billed_amount=billed_amount,
        )
    except IntegrityError:
        return recovery_event.billing_entry

    # Trigger async aggregation billing
    bill_merchant_usage_task.delay(merchant.id)

    return entry


# -------------------------------------------------------
# MONTHLY TRACKING
# -------------------------------------------------------

def get_billed_amount_this_month(merchant):
    """
    Returns total amount successfully billed this month.
    """

    start_of_month = timezone.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    return (
        BillingLedger.objects.filter(
            merchant=merchant,
            billed=True,
            billed_at__gte=start_of_month,
        ).aggregate(total=Sum("billed_amount"))["total"]
        or Decimal("0")
    )


# -------------------------------------------------------
# USAGE BILLING (AGGREGATED → SHOPIFY)
# -------------------------------------------------------

@transaction.atomic
def bill_merchant_usage(merchant):
    """
    Creates ONE Shopify usage charge for all unbilled ledger entries.
    Applies ONLY to usage-based plans.
    """

    plan = merchant.subscription_plan

    if not plan:
        return None

    # ❌ Subscription → do not process usage billing
    if plan.plan_type == "subscription":
        return None

    entries = (
        BillingLedger.objects
        .select_for_update()
        .filter(merchant=merchant, billed=False)
        .order_by("created_at")
    )

    if not entries.exists():
        return None

    total_unbilled = (
        entries.aggregate(total=Sum("billed_amount"))["total"]
        or Decimal("0")
    )

    billed_this_month = get_billed_amount_this_month(merchant)

    # Prefer plan cap, fallback to merchant cap for backward compatibility
    monthly_cap = plan.monthly_usage_cap or getattr(merchant, "monthly_billing_cap", Decimal("0"))

    if monthly_cap:
        remaining_cap = monthly_cap - billed_this_month
        if remaining_cap <= 0:
            return None

        billable_amount = min(total_unbilled, remaining_cap)
    else:
        billable_amount = total_unbilled

    if billable_amount <= 0:
        return None

    # ---------------- Shopify Usage Charge ---------------- #

    usage_record_id = create_usage_charge(
        merchant=merchant,
        amount=billable_amount,
    )

    # ---------------- Ledger Settlement ---------------- #

    remaining = billable_amount
    billed_ids = []

    for entry in entries:
        if remaining <= 0:
            break

        if entry.billed_amount <= remaining:
            remaining -= entry.billed_amount
            billed_ids.append(entry.id)

    BillingLedger.objects.filter(id__in=billed_ids).update(
        billed=True,
        billed_at=timezone.now(),
    )

    return usage_record_id


# -------------------------------------------------------
# MANUAL SETTLEMENT (UTILITY)
# -------------------------------------------------------

def mark_entries_as_billed(entry_ids):
    BillingLedger.objects.filter(
        id__in=entry_ids,
        billed=False,
    ).update(
        billed=True,
        billed_at=timezone.now(),
    )