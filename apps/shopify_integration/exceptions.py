class ShopifyError(Exception):
    """
    Base exception for Shopify integration.
    """


class InvalidShopifyRequest(ShopifyError):
    """
    Raised when a Shopify callback request is malformed.
    """


class InvalidShopifyHMAC(InvalidShopifyRequest):
    """
    Raised when Shopify HMAC validation fails.
    """


class MissingShopParameter(InvalidShopifyRequest):
    """
    Raised when the callback does not include the shop parameter.
    """


class UnknownShop(ShopifyError):
    """
    Raised when the Shopify store is not registered.
    """


class SubscriptionNotFound(ShopifyError):
    """
    Raised when the merchant has no subscription.
    """


class BillingActivationError(ShopifyError):
    """
    Raised when billing activation fails.
    """