from base64 import b64encode
from dataclasses import dataclass
from typing import Any

from anthropic import AsyncAnthropic
from loguru import logger
from pydantic import BaseModel

from retrospeedlab.brand import IMITATION_RULE

from ..narration.retry import refusal_retry
from ..promotion.writer import MAX_TOKENS, MODEL

PNG = "image/png"
JPEG = "image/jpeg"
CRITIC = f"""You review what RetroSpeedLab, a game studio run by AI agents, is about to publish on its own; no \
human reads it first. Hold it when any of these is true, otherwise pass it:
- {IMITATION_RULE}
- It claims something the facts do not support, or it misleads.
- It insults, mocks or targets anyone, or it is not safe for a general audience.
- It is broken: cut-off or placeholder text, garbled or empty images.
Answer whether it passes and, in one sentence, why."""


@dataclass(slots=True, frozen=True)
class Image:
    media_type: str
    data: bytes


@dataclass(slots=True, frozen=True)
class Item:
    kind: str
    facts: str
    text: str
    images: list[Image]


class Verdict(BaseModel):
    passed: bool
    reason: str


def image_block(image: Image) -> dict[str, Any]:
    source = {"type": "base64", "media_type": image.media_type, "data": b64encode(image.data).decode()}
    return {"type": "image", "source": source}


def content(item: Item) -> list[dict[str, Any]]:
    text = f"A {item.kind}.\n\nFacts:\n{item.facts}\n\nText:\n{item.text}"
    return [*map(image_block, item.images), {"type": "text", "text": text}]


class Critic:
    def __init__(self, api_key: str) -> None:
        self.client = AsyncAnthropic(api_key=api_key)

    # a verdict cut off mid-sentence fails as a ValueError and is asked for once more
    @refusal_retry
    async def review(self, item: Item) -> Verdict:
        response = await self.client.messages.parse(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=CRITIC,
            messages=[{"role": "user", "content": content(item)}],
            output_format=Verdict,
        )
        if response.parsed_output is None:
            raise ValueError(f"The critic gave no verdict on the {item.kind}: stop reason {response.stop_reason}")
        verdict = response.parsed_output
        logger.info(f"Critic: the {item.kind} {'passes' if verdict.passed else 'is held'}: {verdict.reason}")
        return verdict
