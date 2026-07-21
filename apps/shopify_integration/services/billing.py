import logging

from django.utils.dateparse import parse_datetime

from apps.billing.models import (
    BillingProvider,
   
)

from apps.shopify_integration.clients import (
    ShopifyAPIError,
    ShopifyClient,
)

logger = logging.getLogger(__name__)


# ==========================================================
# GRAPHQL
# ==========================================================

CREATE_SUBSCRIPTION_MUTATION = """
mutation AppSubscriptionCreate(
    $name: String!,
    $returnUrl: URL!,
    $lineItems: [AppSubscriptionLineItemInput!]!
) {

  appSubscriptionCreate(
    name: $name,
    returnUrl: $returnUrl,
    lineItems: $lineItems
  ) {

    appSubscription {
      id
      name
      status

      createdAt

      currentPeriodEnd

      lineItems {
        id
      }
    }

    confirmationUrl

    userErrors {
      field
      message
    }
  }

}
"""


GET_SUBSCRIPTION_QUERY = """
query GetAppSubscription($id: ID!) {

  node(id: $id) {

    ... on AppSubscription {

      id

      name

      status

      createdAt

      currentPeriodEnd

      lineItems {
        id
      }

    }

  }

}
"""


CANCEL_SUBSCRIPTION_MUTATION = """
mutation CancelSubscription($id: ID!) {

  appSubscriptionCancel(
    id: $id
  ) {

    appSubscription {
      id
      status
    }

    userErrors {
      field
      message
    }

  }

}
"""
# ==========================================================
# HELPERS
# ==========================================================

def _client(merchant) -> ShopifyClient:
    """
    Returns an authenticated Shopify client.
    """

    store = merchant.shopify_store

    return ShopifyClient(
        shop_domain=store.shop_domain,
        access_token=store.access_token,
    )


def _raise_user_errors(result):
    """
    Raise a ShopifyAPIError if Shopify returned user errors.
    """

    errors = result.get("userErrors", [])

    if errors:
        raise ShopifyAPIError(errors)


def _parse_period_end(subscription_data):
    """
    Converts Shopify ISO datetime into a timezone-aware datetime.
    """

    value = subscription_data.get(
        "currentPeriodEnd"
    )

    if not value:
        return None

    return parse_datetime(value)


def _subscription_active(subscription_data) -> bool:
    """
    Returns True when Shopify reports the subscription as active.
    """

    return (
        subscription_data["status"]
        == "ACTIVE"
    )

# ==========================================================
# CREATE SUBSCRIPTION
# ==========================================================

def create_app_subscription(
    *,
    merchant,
    plan,
    provider_config,
    return_url,
):
    """
    Creates a Shopify App Subscription.

    Returns Shopify's subscription object together with the
    merchant approval URL.
    """

    client = _client(merchant)

    variables = {
        "name": plan.name,
        "returnUrl": return_url,
        "lineItems": [
            {
                "plan": {
                    "appRecurringPricingDetails": {
                        "price": {
                            "amount": float(provider_config.amount),
                            "currencyCode": provider_config.currency,
                        },
                        "interval": provider_config.interval.upper(),
                    }
                }
            }
        ],
    }

    logger.info(
        "shopify.subscription.create.started",
        extra={
            "merchant_id": str(merchant.id),
            "plan_id": str(plan.id),
            "provider": BillingProvider.SHOPIFY,
        },
    )

    data = client.graphql(
        query=CREATE_SUBSCRIPTION_MUTATION,
        variables=variables,
    )

    result = data["appSubscriptionCreate"]

    _raise_user_errors(result)

    subscription = result["appSubscription"]

    logger.info(
        "shopify.subscription.create.completed",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": subscription["id"],
            "status": subscription["status"],
        },
    )

    return {
        "subscription": subscription,
        "confirmation_url": result["confirmationUrl"],
    }

# ==========================================================
# GET SUBSCRIPTION
# ==========================================================

def get_app_subscription(
    *,
    merchant,
    subscription_id,
):
    """
    Retrieve the latest state of an App Subscription
    from Shopify.
    """

    client = _client(merchant)

    logger.info(
        "shopify.subscription.retrieve.started",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": subscription_id,
        },
    )

    data = client.graphql(
        query=GET_SUBSCRIPTION_QUERY,
        variables={
            "id": subscription_id,
        },
    )

    subscription = data.get("node")

    if subscription is None:
        raise ShopifyAPIError(
            f"Subscription '{subscription_id}' does not exist."
        )

    logger.info(
        "shopify.subscription.retrieve.completed",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": subscription["id"],
            "status": subscription["status"],
        },
    )

    return subscription


# ==========================================================
# CANCEL SUBSCRIPTION
# ==========================================================

def cancel_app_subscription(
    *,
    merchant,
    provider_subscription_id,
):
    """
    Cancel an existing Shopify App Subscription.
    """

    client = _client(merchant)

    logger.info(
        "shopify.subscription.cancel.started",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": provider_subscription_id,
        },
    )

    data = client.graphql(
        query=CANCEL_SUBSCRIPTION_MUTATION,
        variables={
            "id": provider_subscription_id,
        },
    )

    result = data["appSubscriptionCancel"]

    _raise_user_errors(result)

    subscription = result["appSubscription"]

    logger.info(
        "shopify.subscription.cancel.completed",
        extra={
            "merchant_id": str(merchant.id),
            "subscription_id": subscription["id"],
            "status": subscription["status"],
        },
    )

    return subscription
