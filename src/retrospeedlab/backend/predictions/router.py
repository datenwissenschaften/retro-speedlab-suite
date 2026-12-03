from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from ..database import utc_now
from ..upload_key import require_chat_key
from .desk import PredictionDesk

MODERATOR_LEVEL = 500
MODERATORS_ONLY = "Only the broadcaster and moderators can start a prediction."


def predict_router(desk: PredictionDesk) -> APIRouter:
    router = APIRouter(
        prefix="/chat",
        tags=["chat"],
        default_response_class=PlainTextResponse,
        dependencies=[Depends(require_chat_key)],
    )

    @router.get("/predict")
    async def predict(level: Annotated[int, Query()]) -> str:
        if level < MODERATOR_LEVEL:
            return MODERATORS_ONLY
        return await desk.start(utc_now())

    return router
