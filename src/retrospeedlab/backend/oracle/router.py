from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Response, status
from loguru import logger

from ..database import utc_now
from .feed import OracleAnswer, OracleAnswers, OracleFeed, Spoken, fit_for_stream


def oracle_router(feed: OracleFeed, key: str) -> APIRouter:
    """The ask app tells what the Oracle answered on the web; the stream overlay polls it like the other live data."""
    router = APIRouter(prefix="/live", tags=["live"])

    @router.get("/oracle")
    def read_oracle() -> OracleAnswers:
        return OracleAnswers(items=feed.items())

    @router.post("/oracle", status_code=status.HTTP_204_NO_CONTENT)
    def spoke(spoken: Spoken, x_api_key: Annotated[str, Header()]) -> Response:
        if not compare_digest(x_api_key.encode(), key.encode()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
        if fit_for_stream(spoken):
            feed.add(OracleAnswer(question=spoken.question, answer=spoken.answer, at=utc_now()))
        else:
            logger.info("An Ask me anything answer stays off the stream")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
