from django.core.signing import TimestampSigner, BadSignature, SignatureExpired

signer = TimestampSigner()


def sign_token(data: str) -> str:
    return signer.sign(data)


def unsign_token(token: str, max_age: int = 86400):
    try:
        return signer.unsign(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None