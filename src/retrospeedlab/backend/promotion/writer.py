from typing import TypeVar

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from ..narration.line import writing_limit
from ..narration.retry import refusal_retry
from .copy import (
    CAPTION_LIMIT,
    HOOK_LIMIT,
    TITLE_LIMIT,
    PostCopy,
    ShortCopy,
    checked_post,
    checked_short,
)
from .dimensions import HOOK, HOOKS, instructions
from .event import PromotionEvent
from .style import STYLE_GUIDE
from .usage import Spent

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 4000
EFFORT = "low"
LINK_FACT = "The link, added under the text for you, where the reader plays free in the browser"
ABOUT = """RetroSpeedLab is a project, not an AI. Two separate AIs take part in it: an AI game designer made the 24 \
original 8-bit RetroSpeedLab24 games, and the speedrun AI, the project's search, finds the fastest inputs for them \
live on Twitch. Every record replays frame-exact from power-on before it counts. The speedrun AI is the player: it \
sets, cuts and beats the times."""
POSTS = f"""{ABOUT}
Write one Bluesky post about one event from the facts below, in one or two sentences.
Shape it as the rules after the facts say.
{STYLE_GUIDE}"""
SHORT = f"""{ABOUT}
Write the on-screen text for a vertical YouTube Short of the gameplay in the facts.
The Short flashes the finish, plays the last stretch of the run up to the finish with the verified clock on screen, \
and loops.
- variants: two clearly different variants, each with
  - title: the YouTube title, at most {writing_limit(TITLE_LIMIT)} characters, specific and curious, \
naming the game and the result;
  - hook: the first 2 seconds on screen, at most {writing_limit(HOOK_LIMIT)} characters, the concrete result, \
naming the speedrun AI as the player.
- description: two or three sentences for the YouTube description: what the speedrun AI did, with the times as the \
facts write them; that the game is one of the RetroSpeedLab24 games an AI game designer made; last, an invitation to \
race the AI or beat its time, free in the browser, at the link.
- start: caption as the run starts playing, at most {writing_limit(CAPTION_LIMIT)} characters.
- chase: caption half-way through, at most {writing_limit(CAPTION_LIMIT)} characters, the time to beat or the stakes.
- finish: caption on the finish frame, at most {writing_limit(CAPTION_LIMIT)} characters, the result.
On screen a saved time is faster or cut, never lost. Write every time exactly as the facts do: a time of a minute \
or more as m:ss.cc like 1:41.33, a shorter time or a saving with its unit s.
{STYLE_GUIDE}"""

Copy = TypeVar("Copy", bound=BaseModel)


def fact_prompt(facts: str) -> str:
    return f"Facts:\n{facts}"


def post_prompt(facts: str, dimensions: dict[str, str]) -> str:
    return f"{fact_prompt(facts)}\n\nRules:\n{instructions(dimensions)}"


def short_prompt(facts: str, dimensions: dict[str, str]) -> str:
    return f"{fact_prompt(facts)}\n\nRule for both hooks:\n- {HOOKS[dimensions[HOOK]]}"


def refused_prompt(refusal: ValueError) -> str:
    return f"Your last post was refused: {refusal}. Write a new one that keeps every rule."


class Writer:
    def __init__(self, api_key: str) -> None:
        self.client = AsyncAnthropic(api_key=api_key)
        self.spent: list[Spent] = []

    def drained(self) -> list[Spent]:
        spent, self.spent = self.spent, []
        return spent

    def facts(self, event: PromotionEvent) -> str:
        return f"{event.fact_text}\n- {LINK_FACT}: {event.link}"

    async def written(self, system: str, content: str, shape: type[Copy]) -> Copy:
        response = await self.client.messages.parse(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": content}],
            output_format=shape,
            output_config={"effort": EFFORT},
        )
        self.spent.append(Spent(MODEL, response.usage.input_tokens, response.usage.output_tokens))
        if response.parsed_output is None:
            raise ValueError(f"Claude wrote no {shape.__name__}: stop reason {response.stop_reason}")
        return response.parsed_output

    async def checked_post(self, prompt: str, facts: str, dimensions: dict[str, str]) -> PostCopy:
        return checked_post(await self.written(POSTS, prompt, PostCopy), facts, dimensions)

    async def post(self, event: PromotionEvent, dimensions: dict[str, str]) -> PostCopy:
        facts = self.facts(event)
        prompt = post_prompt(facts, dimensions)
        try:
            return await self.checked_post(prompt, facts, dimensions)
        except ValueError as refusal:
            return await self.checked_post(f"{prompt}\n\n{refused_prompt(refusal)}", facts, dimensions)

    @refusal_retry
    async def short(self, event: PromotionEvent, dimensions: dict[str, str]) -> ShortCopy:
        facts = self.facts(event)
        return checked_short(await self.written(SHORT, short_prompt(facts, dimensions), ShortCopy), facts, dimensions)
