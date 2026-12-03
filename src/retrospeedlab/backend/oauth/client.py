from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class OAuthClient:
    provider: str
    client_id: str
    redirect_uri: str
    authorize_url: Callable[[str], str]
    request_token: Callable[[dict[str, str]], Awaitable[dict]]
