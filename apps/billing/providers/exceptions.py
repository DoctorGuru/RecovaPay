class BillingProviderError(Exception):
    """
    Base exception for billing providers.
    """


class CheckoutError(BillingProviderError):
    """
    Raised when checkout creation fails.
    """


class PaymentVerificationError(BillingProviderError):
    """
    Raised when payment verification fails.
    """


class CustomerError(BillingProviderError):
    """
    Raised when customer creation fails.
    """


class SubscriptionError(BillingProviderError):
    """
    Raised when subscription operations fail.
    """


class WebhookVerificationError(BillingProviderError):
    """
    Raised when webhook verification fails.
    """