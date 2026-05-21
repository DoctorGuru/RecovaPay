from decimal import Decimal

def send(recipient, message, **kwargs):
    """
    Mock provider for testing & development.
    Always succeeds.
    """

    return {
        "delivered": True,
        "cost": Decimal("0.05"),
        "provider": "mock",
        "message_id": "mock-id-123"
    }