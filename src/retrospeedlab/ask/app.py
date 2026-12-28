import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from agentic_data_analyst import network_key
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel, ConfigDict

from retrospeedlab.addresses import DOCS_URL, WWW_URL
from retrospeedlab.ask.desk import Desk
from retrospeedlab.ask.domain import AnswerStyle
from retrospeedlab.ask.feed import StreamFeed
from retrospeedlab.ask.games import Starters, starters
from retrospeedlab.ask.proof import ProofOfWork
from retrospeedlab.ask.reply import ReplyShown, shown

# The lake exports at night; an hourly look picks the new snapshot up within the hour.
REFRESH_SECONDS = 3600
# The Oracle overlay on the website and the docs loads its script from here and asks across origins.
EMBEDDING_ORIGINS = [WWW_URL, DOCS_URL]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    # The visitor's ALTCHA solution, base64 as the widget hands it over.
    altcha: str
    # The visit's answer_style variant, or the shipped one.
    style: AnswerStyle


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


def create_app(desk: Desk, proof: ProofOfWork, feed: StreamFeed, files: Path) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        refresher = asyncio.create_task(keep_fresh(desk))
        yield
        refresher.cancel()

    app = FastAPI(title="Ask me anything", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        CORSMiddleware, allow_origins=EMBEDDING_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"]
    )

    async def health() -> dict[str, str]:
        return {"status": "ok"}

    async def challenge(response: Response) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        return proof.challenge()

    async def ask(question: Question, request: Request, background: BackgroundTasks) -> ReplyShown:
        if request.client is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The visitor's address is unknown")
        refusal = proof.refusal(question.altcha)
        if refusal is not None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=refusal)
        address = request.client.host
        reply = await desk.guarded[question.style].ask(question.question, desk.visitors, address, network_key(address))
        logger.info(f"Ask me anything: a question was {reply.outcome}")
        background.add_task(feed.tell, question.question, reply)
        return shown(reply, desk.records)

    async def today(response: Response) -> Starters:
        # Today's daily turns at midnight UTC; an hour's cache keeps the starters at most an hour behind.
        response.headers["Cache-Control"] = f"public, max-age={REFRESH_SECONDS}"
        return starters(desk.now().date())

    # The jar lives inline on the website and the docs; the app's own address only serves its files.
    async def website() -> RedirectResponse:
        return RedirectResponse(f"{WWW_URL}/", status_code=status.HTTP_308_PERMANENT_REDIRECT)

    app.add_api_route("/", website, methods=["GET"])
    app.add_api_route("/health", health, methods=["GET"])
    app.add_api_route("/api/challenge", challenge, methods=["GET"])
    app.add_api_route("/api/ask", ask, methods=["POST"])
    app.add_api_route("/api/starters", today, methods=["GET"])
    app.mount("/", StaticFiles(directory=files), name="files")
    return app
