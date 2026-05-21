from abc import ABC, abstractmethod
from typing import Dict

from apps.ingestion.types import PaymentFailureEvent


class BaseAdapter(ABC):

    @staticmethod
    @abstractmethod
    def is_failed_payment(data: Dict) -> bool:
        pass

    @staticmethod
    @abstractmethod
    def extract_payment_failure(data: Dict) -> PaymentFailureEvent:
        pass