import hmac
from hashlib import sha256

PREFIX = "sha256="


def signed(body: bytes, signature: str, secret: str) -> bool:
    expected = PREFIX + hmac.new(secret.encode(), body, sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
