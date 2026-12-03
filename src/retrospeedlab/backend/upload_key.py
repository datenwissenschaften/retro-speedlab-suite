from secrets import compare_digest
from typing import Annotated

from fastapi import Header, HTTPException, Query, status

from .config import CHAT_COMMAND_KEY, STREAM_API_KEY, UPLOAD_API_KEY


def _require(given: str, expected: str) -> None:
    if not compare_digest(given.encode(), expected.encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


def require_upload_key(x_api_key: Annotated[str, Header()]) -> None:
    _require(x_api_key, UPLOAD_API_KEY)


def require_stream_key(x_api_key: Annotated[str, Header()]) -> None:
    _require(x_api_key, STREAM_API_KEY)


def require_chat_key(key: Annotated[str, Query()]) -> None:
    _require(key, CHAT_COMMAND_KEY)
