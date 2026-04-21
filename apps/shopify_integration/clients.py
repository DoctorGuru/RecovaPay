import requests


class ShopifyClient:
    def __init__(self, shop_domain: str, access_token: str):
        self.base_url = f"https://{shop_domain}/admin/api/2024-01"
        self.session = requests.Session()
        self.session.headers.update({
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json",
        })

    def _get(self, path: str):
        response = self.session.get(self.base_url + path, timeout=10)
        response.raise_for_status()
        return response.json()

    def graphql(self, query: str, variables: dict = None):
        response = self.session.post(
            self.base_url + "/graphql.json",
            json={
                "query": query,
                "variables": variables or {},
            },
            timeout=15,
        )

        response.raise_for_status()
        payload = response.json()

        if "errors" in payload:
            raise Exception(payload["errors"])

        return payload["data"]