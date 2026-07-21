import logging
from decimal import Decimal

import requests

from django.conf import settings
from django.utils.dateparse import parse_datetime

from apps.customers.models import Customer


logger = logging.getLogger(__name__)


def fetch_customers(store, page_info=None, limit=250):
    """
    Fetch customers from Shopify.

    Returns:
        customers
        next_page_url
    """

    url = (
        f"https://{store.shop_domain}"
        f"/admin/api/{settings.SHOPIFY_API_VERSION}"
        "/customers.json"
    )

    params = {
        "limit": limit,
    }

    if page_info:
        params = {
            "page_info": page_info,
            "limit": limit,
        }

    response = requests.get(
        url,
        headers={
            "X-Shopify-Access-Token": store.access_token,
        },
        params=params,
        timeout=20,
    )

    response.raise_for_status()

    customers = response.json().get(
        "customers",
        [],
    )

    next_page = None

    link = response.headers.get("Link")

    if link and 'rel="next"' in link:

        next_page = (
            link.split(";")[0]
            .strip("<>")
        )

    return customers, next_page

def sync_customer(store, data):
    """
    Create or update one customer.
    """

    Customer.objects.update_or_create(
        merchant=store.merchant,
        source="shopify",
        external_id=str(data["id"]),
        defaults={
            "email": data.get("email", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "phone": data.get("phone"),
            "accepts_marketing": data.get(
                "accepts_marketing",
                False,
            ),
            "verified_email": data.get(
                "verified_email",
                False,
            ),
            "orders_count": data.get(
                "orders_count",
                0,
            ),
            "total_spent": Decimal(
                data.get(
                    "total_spent",
                    "0",
                )
            ),
            "currency": data.get(
                "currency",
                "",
            ),
            "state": data.get(
                "default_address",
                {},
            ).get(
                "province",
                "",
            ),
            "country": data.get(
                "default_address",
                {},
            ).get(
                "country",
                "",
            ),
            "tags": data.get(
                "tags",
                "",
            ),
            "created_at_platform": parse_datetime(
                data.get("created_at")
            ),
            "updated_at_platform": parse_datetime(
                data.get("updated_at")
            ),
        },
    )

def sync_all_customers(store):
        """
        Synchronize every Shopify customer.
        """

        synced = 0

        next_page = None

        while True:

            customers, next_page = fetch_customers(
                store,
                page_info=next_page,
            )

            for customer in customers:

                sync_customer(
                    store,
                    customer,
                )

                synced += 1

            if not next_page:
                break

        logger.info(
            "shopify.customers.synced",
            extra={
                "shop": store.shop_domain,
                "count": synced,
            },
        )

        return synced