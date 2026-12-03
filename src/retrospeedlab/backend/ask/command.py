from typing import Any

import httpx
from loguru import logger

from retrospeedlab.addresses import ASK_URL
from retrospeedlab.retry import transient_retry

from ..discord.post import DISCORD_API, REQUEST_TIMEOUT_SECONDS
from ..promotion.review import clicker

APPLICATION_COMMAND = 2
DEFERRED_REPLY = 5
NAME = "ask"
QUESTION = "question"
DISCORD_LIMIT = 2000
# An answer takes a few model rounds; Discord keeps the interaction open for 15 minutes.
ANSWER_TIMEOUT_SECONDS = 180.0
UNAVAILABLE = "Ask me anything cannot answer right now. Please try again later."
FOOTER = f"\n-# Ask more at <{ASK_URL}>"
STRING_OPTION = 3
COMMAND = {
    "name": NAME,
    "description": "Ask a question about RetroSpeedLab's runs, records, games, highscores and streams",
    "options": [
        {"type": STRING_OPTION, "name": QUESTION, "description": "Your question in plain language", "required": True}
    ],
}


@transient_retry
async def register(token: str) -> None:
    """Offer /ask in Discord; creating a global command with a known name updates it."""
    headers = {"Authorization": f"Bot {token}"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        application = await client.get(f"{DISCORD_API}/applications/@me", headers=headers)
        application.raise_for_status()
        response = await client.post(
            f"{DISCORD_API}/applications/{application.json()['id']}/commands", headers=headers, json=COMMAND
        )
        response.raise_for_status()
    logger.info("Ask me anything: /ask is offered on Discord")


def is_ask(interaction: dict[str, Any]) -> bool:
    return interaction["type"] == APPLICATION_COMMAND and interaction["data"]["name"] == NAME


def question_of(interaction: dict[str, Any]) -> str:
    return next(option["value"] for option in interaction["data"]["options"] if option["name"] == QUESTION)


def discord_text(answer: str) -> str:
    return answer[: DISCORD_LIMIT - len(FOOTER)] + FOOTER


async def asked(key: str, question: str, user: str) -> str:
    async with httpx.AsyncClient(timeout=ANSWER_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{ASK_URL}/api/discord",
            json={"question": question, "user": user},
            headers={"Authorization": f"Bearer {key}"},
        )
        response.raise_for_status()
    return response.json()["text"]


@transient_retry
async def edit_reply(application: str, token: str, text: str) -> None:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.patch(
            f"{DISCORD_API}/webhooks/{application}/{token}/messages/@original",
            json={"content": text, "allowed_mentions": {"parse": []}},
        )
        response.raise_for_status()


async def answer_later(key: str, interaction: dict[str, Any]) -> None:
    try:
        answer = await asked(key, question_of(interaction), clicker(interaction))
    except httpx.HTTPError as error:
        logger.warning(f"Ask me anything: the /ask of a Discord user got no answer: {error!r}")
        answer = UNAVAILABLE
    await edit_reply(interaction["application_id"], interaction["token"], discord_text(answer))
