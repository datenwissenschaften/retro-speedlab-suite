import asyncio
from collections.abc import Callable

import httpx
from loguru import logger

from ..narration.line import validated_line
from ..narration.openrouter import complete
from ..narration.retry import refusal_retry

WRITING_SECONDS = 90.0
EXPECTED = (httpx.HTTPError, ValueError, LookupError, TimeoutError)

Check = Callable[[str], str]


def one_line(facts: str, limit: int) -> Check:
    return lambda text: validated_line(" ".join(text.split()), facts, limit)


@refusal_retry
async def write_post(openrouter: dict[str, str], system: str, prompt: str, check: Check) -> str:
    return check(await complete(openrouter, system, prompt))


async def written(openrouter: dict[str, str] | None, system: str, prompt: str, check: Check, fallback: str) -> str:
    if openrouter is None:
        return fallback
    try:
        async with asyncio.timeout(WRITING_SECONDS):
            return await write_post(openrouter, system, prompt, check)
    except EXPECTED as error:
        logger.warning(f"Discord posts the fixed text, the model did not write it: {error!r}")
        return fallback
