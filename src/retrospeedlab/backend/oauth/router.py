from secrets import token_urlsafe

from cachetools import TTLCache
from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from pydantic import BaseModel

from ..upload_key import require_stream_key
from .session import OAuthSession

STATE_BYTES = 32
STATE_SECONDS = 600
PENDING_STATES = 16


class Authorization(BaseModel):
    authorize_url: str


def oauth_router(session: OAuthSession) -> APIRouter:
    provider = session.client.provider
    router = APIRouter(prefix=f"/{provider}", tags=[provider])
    states: TTLCache[str, bool] = TTLCache(maxsize=PENDING_STATES, ttl=STATE_SECONDS)

    @router.post("/connect", dependencies=[Depends(require_stream_key)])
    def connect() -> Authorization:
        state = token_urlsafe(STATE_BYTES)
        states[state] = True
        return Authorization(authorize_url=session.client.authorize_url(state))

    @router.get("/callback")
    async def callback(code: str, state: str) -> dict[str, bool]:
        if state not in states:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Start with POST /{provider}/connect")
        del states[state]
        try:
            await session.connect(code)
        except PermissionError as error:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error
        logger.info(f"{provider} is connected")
        return {"connected": True}

    return router
