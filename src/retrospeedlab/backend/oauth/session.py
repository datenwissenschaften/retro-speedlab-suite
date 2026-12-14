import math
import time

import httpx

from .client import OAuthClient
from .store import store_refresh_token, stored_refresh_token

EXPIRY_MARGIN_SECONDS = 60
REFUSED = (400, 401)


class OAuthSession:
    def __init__(self, client: OAuthClient) -> None:
        self.client = client
        self.access_token = ""
        self.expires_at = -math.inf

    @property
    def connected(self) -> bool:
        return time.monotonic() < self.expires_at

    async def token(self) -> str:
        if time.monotonic() < self.expires_at:
            return self.access_token
        provider = self.client.provider
        form = {"grant_type": "refresh_token", "refresh_token": stored_refresh_token(provider)}
        try:
            grant = await self.client.request_token(form)
        except httpx.HTTPStatusError as error:
            if error.response.status_code in REFUSED:
                raise LookupError(
                    f"{provider} refused the stored refresh token: POST /{provider}/connect with the stream key"
                ) from error
            raise
        self._keep(grant)
        return self.access_token

    def forget(self) -> None:
        self.expires_at = -math.inf

    async def connect(self, code: str) -> None:
        form = {"grant_type": "authorization_code", "redirect_uri": self.client.redirect_uri, "code": code}
        self._keep(await self.client.request_token(form))

    def _keep(self, grant: dict) -> None:
        store_refresh_token(self.client.provider, grant["refresh_token"])
        self.access_token = grant["access_token"]
        self.expires_at = time.monotonic() + grant["expires_in"] - EXPIRY_MARGIN_SECONDS
