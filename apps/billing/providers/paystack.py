import hmac
import hashlib
import requests

from django.conf import settings

from .base import BaseProvider


class PaystackProvider(BaseProvider):

    BASE_URL = "https://api.paystack.co"

    def create_payment_link(self, *, amount, currency, email, reference):
        url = f"{self.BASE_URL}/transaction/initialize"

        payload = {
            "email": email,
            "amount": int(float(amount) * 100),
            "currency": currency,
            "reference": reference,
            "callback_url": settings.BILLING_SUCCESS_URL,
        }

        headers = {
            "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
            "Content-Type": "application/json",
        }

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=20,
        )

        data = response.json()

        if not data.get("status"):
            raise Exception(f"Paystack error: {data.get('message')}")

        return {
            "payment_link": data["data"]["authorization_url"],
            "reference": data["data"]["reference"],
        }

    def verify_webhook(self, request) -> bool:
        signature = request.headers.get("x-paystack-signature")

        if not signature:
            return False

        computed = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode(),
            request.body,
            hashlib.sha512,
        ).hexdigest()

        return hmac.compare_digest(computed, signature)

    def parse_webhook(self, payload: dict) -> dict:

        event = payload.get("event")

        data = payload.get("data", {})

        reference = data.get("reference")

        # ------------------------
        # SUCCESS
        # ------------------------
        if event == "charge.success":
            return {
                "status": "success",
                "reference": reference,
            }

        # ------------------------
        # FAILURE
        # ------------------------
        if event == "charge.failed":
            return {
                "status": "failed",
                "reference": reference,
                "reason": data.get("gateway_response"),
            }

        return {"status": "ignored"}