from decimal import Decimal


class BaseProvider:
    """
    Base messaging provider.
    All providers MUST return a standardized response.
    """

    def send(self, *, recipient: str, context: dict) -> dict:
        raise NotImplementedError("Provider must implement send()")

    def success_response(self, *, cost=0, external_id=None):
        return {
            "delivered": True,
            "cost": Decimal(str(cost)),
            "external_id": external_id,
            "error": None,
        }

    def failure_response(self, *, error="unknown error"):
        return {
            "delivered": False,
            "cost": Decimal("0"),
            "external_id": None,
            "error": error,
        }