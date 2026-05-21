import json

import pytest
from django.urls import reverse

from tests.factories.merchant_factory import MerchantFactory


@pytest.mark.django_db

def test_shopify_webhook(client):
    merchant = MerchantFactory(
        metadata={
            "shop_domain": "test-store.myshopify.com"
        }
    )

    payload = {
        "id": "123",
        "status": "failed",
    }

    response = client.post(
        "/ingestion/shopify/",
        data=json.dumps(payload),
        content_type="application/json",
        HTTP_X_SHOPIFY_SHOP_DOMAIN="test-store.myshopify.com",
    )

    assert response.status_code == 200