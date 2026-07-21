import logging

import requests
from config.settings import base as settings


logger = logging.getLogger(__name__)


class ShopifyAPIError(Exception):
    """
    Raised when Shopify returns an API error.
    """


class ShopifyClient:
    """
    Shopify REST + GraphQL client.

    A lightweight wrapper around Shopify APIs.
    """

    DEFAULT_TIMEOUT = 30

    def __init__(
        self,
        shop_domain: str,
        access_token: str,
    ):
        self.base_url = (
            f"https://{shop_domain}"
            f"/admin/api/{settings.SHOPIFY_API_VERSION}"
        )

        self.session = requests.Session()

        self.session.headers.update(
            {
                "X-Shopify-Access-Token": access_token,
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    # ==========================================================
    # REST
    # ==========================================================

    def get(
        self,
        path: str,
    ):
        response = self.session.get(
            self.base_url + path,
            timeout=self.DEFAULT_TIMEOUT,
        )

        response.raise_for_status()

        return response.json()

    def post(
        self,
        path: str,
        payload: dict,
    ):
        response = self.session.post(
            self.base_url + path,
            json=payload,
            timeout=self.DEFAULT_TIMEOUT,
        )

        response.raise_for_status()

        return response.json()

    # ==========================================================
    # GRAPHQL
    # ==========================================================

    def graphql(
        self,
        *,
        query: str,
        variables: dict | None = None,
    ):
        response = self.session.post(
            self.base_url + "/graphql.json",
            json={
                "query": query,
                "variables": variables or {},
            },
            timeout=self.DEFAULT_TIMEOUT,
        )

        response.raise_for_status()

        payload = response.json()

        #
        # Top-level GraphQL errors
        #
        if payload.get("errors"):
            logger.exception(
                "shopify.graphql.errors",
                extra={
                    "errors": payload["errors"],
                },
            )

            raise ShopifyAPIError(
                payload["errors"],
            )

        return payload["data"]