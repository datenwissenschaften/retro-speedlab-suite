from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ..upload_key import require_stream_key
from .clips import ClipMaker


def clip_router(maker: ClipMaker) -> APIRouter:
    router = APIRouter(prefix="/live", tags=["live"])

    @router.post("/clips", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_stream_key)])
    async def shown(part: Annotated[str, Query()]) -> None:
        await maker.shown(part)

    return router
