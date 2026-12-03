from typing import Any

from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

PING = 1
COMPONENT = 3
PONG = 1
REPLY = 4
UPDATE_MESSAGE = 7
EPHEMERAL = 64
ACTION_ROW = 1
BUTTON = 2
GREEN = 3
RED = 4


class InvalidSignature(ValueError):
    pass


def verify(public_key: str, signature: str, timestamp: str, body: bytes) -> None:
    try:
        VerifyKey(bytes.fromhex(public_key)).verify(timestamp.encode() + body, bytes.fromhex(signature))
    except (BadSignatureError, ValueError) as error:
        raise InvalidSignature("The Discord signature does not match") from error


def clicker(interaction: dict[str, Any]) -> str:
    return (interaction["member"]["user"] if "member" in interaction else interaction["user"])["id"]


def private_reply(text: str) -> dict[str, object]:
    return {"type": REPLY, "data": {"content": text, "flags": EPHEMERAL}}
