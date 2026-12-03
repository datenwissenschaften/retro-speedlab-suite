import asyncio
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from agentic_data_analyst import RateLimit, Reply
from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel, ConfigDict

from retrospeedlab.ask.desk import Desk

# The lake exports at night; an hourly look picks the new snapshot up within the hour.
REFRESH_SECONDS = 3600
BEARER = "Bearer "


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str


class DiscordQuestion(Question):
    user: str


class QueryShown(BaseModel):
    sql: str
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]
    truncated: bool


class ReplyShown(BaseModel):
    text: str
    outcome: str
    queries: list[QueryShown]


def shown(reply: Reply) -> ReplyShown:
    queries = () if reply.answer is None else reply.answer.queries
    return ReplyShown(
        text=reply.text,
        outcome=reply.outcome,
        queries=[
            QueryShown(
                sql=query.sql, columns=query.result.columns, rows=query.result.rows, truncated=query.result.truncated
            )
            for query in queries
        ],
    )


async def refresh(desk: Desk) -> None:
    if await asyncio.to_thread(desk.snapshot.fetch):
        desk.renew()
        logger.info("Ask me anything: answering from the new snapshot")


async def keep_fresh(desk: Desk) -> None:
    while True:
        await asyncio.sleep(REFRESH_SECONDS)
        try:
            await refresh(desk)
        except OSError as error:
            logger.warning(f"Ask me anything: the snapshot stays as it was: {error!r}")


def create_app(desk: Desk, discord_key: str, page: Path) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        refresher = asyncio.create_task(keep_fresh(desk))
        yield
        refresher.cancel()

    app = FastAPI(title="Ask me anything", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    async def asked(question: str, rate: RateLimit, front: str, asker: str) -> ReplyShown:
        reply = await desk.guarded.ask(question, rate, f"{front}:{asker}")
        logger.info(f"Ask me anything: a {front} question was {reply.outcome}")
        return shown(reply)

    async def health() -> dict[str, str]:
        return {"status": "ok"}

    async def ask(question: Question, request: Request) -> ReplyShown:
        if request.client is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The visitor's address is unknown")
        return await asked(question.question, desk.visitors, "web", request.client.host)

    async def discord(question: DiscordQuestion, authorization: Annotated[str, Header()]) -> ReplyShown:
        if not secrets.compare_digest(authorization, f"{BEARER}{discord_key}"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Only the backend asks for Discord")
        return await asked(question.question, desk.discord, "discord", question.user)

    app.add_api_route("/health", health, methods=["GET"])
    app.add_api_route("/api/ask", ask, methods=["POST"])
    app.add_api_route("/api/discord", discord, methods=["POST"])
    app.mount("/", StaticFiles(directory=page, html=True), name="page")
    return app
