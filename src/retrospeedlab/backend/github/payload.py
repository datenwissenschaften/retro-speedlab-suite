from typing import Any

Payload = dict[str, Any]


def repository(payload: Payload) -> str:
    return payload["repository"]["name"]
