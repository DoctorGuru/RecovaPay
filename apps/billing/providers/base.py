from abc import ABC
from abc import abstractmethod

from apps.billing.providers.types import (
    PaymentVerification,
    ProviderSubscription,
)


class BaseBillingProvider(ABC):
    """
    Base contract for every billing provider.
    """

    @abstractmethod
    def create_subscription(
        self,
        *,
        merchant,
        plan,
        return_url,
    ) -> ProviderSubscription:
        """
        Create a subscription with the provider.
        """
        raise NotImplementedError

    @abstractmethod
    def verify_payment(
        self,
        *,
        merchant,
        reference: str,
    ) -> PaymentVerification:
        """
        Verify a payment/subscription with the provider.
        """
        raise NotImplementedError

    @abstractmethod
    def cancel_subscription(
        self,
        *,
        subscription,
    ) -> None:
        """
        Cancel a subscription with the provider.
        """
        raise NotImplementedError