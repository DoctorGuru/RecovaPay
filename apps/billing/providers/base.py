class BaseProvider:
    def create_payment_link(self, *, amount, currency, email, reference):
        raise NotImplementedError

    def parse_webhook(self, payload: dict) -> dict:
        raise NotImplementedError

    def verify_webhook(self, request) -> bool:
        raise NotImplementedError