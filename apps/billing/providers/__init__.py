from .paystack import PaystackProvider

PROVIDERS = {
    "paystack": PaystackProvider(),
}


def get_provider(name: str):
    provider = PROVIDERS.get(name)

    if not provider:
        raise ValueError(f"Unsupported provider: {name}")

    return provider