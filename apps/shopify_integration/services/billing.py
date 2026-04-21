from apps.shopify_integration.clients import ShopifyClient


def create_usage_charge(merchant, amount):

    client = ShopifyClient(
        shop_domain=merchant.shop_domain,
        access_token=merchant.access_token,
    )

    mutation = """
    mutation AppUsageRecordCreate($lineItemId: ID!, $price: MoneyInput!) {
      appUsageRecordCreate(
        subscriptionLineItemId: $lineItemId
        price: $price
        description: "Recovered revenue fees"
      ) {
        appUsageRecord { id }
        userErrors { message }
      }
    }
    """

    data = client.graphql(
        query=mutation,
        variables={
            "lineItemId": merchant.usage_line_item_id,
            "price": {
                "amount": str(amount),
                "currencyCode": "USD",
            },
        },
    )

    result = data["appUsageRecordCreate"]

    if result["userErrors"]:
        raise Exception(result["userErrors"])

    return result["appUsageRecord"]["id"]

import requests
from django.conf import settings


def create_recurring_charge(*, merchant, plan):
    """
    Creates a Shopify recurring charge and returns confirmation URL.
    """

    payload = {
        "recurring_application_charge": {
            "name": plan.name,
            "price": float(plan.monthly_price),
            "return_url": f"{settings.SHOPIFY_APP_URL}/billing/confirm/",
            "test": settings.SHOPIFY_TEST_MODE,  # True in dev
        }
    }

    response = requests.post(
        f"https://{merchant.shop_domain}/admin/api/{settings.SHOPIFY_API_VERSION}/recurring_application_charges.json",
        json=payload,
        headers={
            "X-Shopify-Access-Token": merchant.access_token,
        },
        timeout=10,
    )

    response.raise_for_status()

    data = response.json()["recurring_application_charge"]

    return {
        "confirmation_url": data["confirmation_url"],
        "charge_id": data["id"],
    }

def activate_recurring_charge(*, merchant, charge_id):
    """
    Confirms charge is accepted and activates subscription.
    """

    response = requests.get(
        f"https://{merchant.shop_domain}/admin/api/{settings.SHOPIFY_API_VERSION}/recurring_application_charges/{charge_id}.json",
        headers={
            "X-Shopify-Access-Token": merchant.access_token,
        },
        timeout=10,
    )

    response.raise_for_status()

    charge = response.json()["recurring_application_charge"]

    if charge["status"] != "active":
        return False

    merchant.shopify_recurring_charge_id = charge_id
    merchant.subscription_active = True
    merchant.save(update_fields=[
        "shopify_recurring_charge_id",
        "subscription_active",
    ])

    return True