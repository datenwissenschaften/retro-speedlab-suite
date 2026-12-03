import re

from pydantic import BaseModel

from ..narration.line import refuse
from .dimensions import HOOK, LONG_POST, follows, opens_as
from .style import checked

VARIANTS = 2
TITLE_LIMIT = 80
HOOK_LIMIT = 44
CAPTION_LIMIT = 34
DESCRIPTION_LIMIT = 500
LOSS = re.compile(r"\blos(?:e|es|t|ing)\b", re.IGNORECASE)
BARE_TIME = re.compile(r"(?<![\d:])\d+\.\d+(?![\d.]|\s?s\b)")
PLAYER = re.compile(r"\bAI\b")


class PostCopy(BaseModel):
    bluesky: str


class ShortVariant(BaseModel):
    title: str
    hook: str


class ShortCopy(BaseModel):
    variants: list[ShortVariant]
    description: str
    start: str
    chase: str
    finish: str


def two_variants(texts: list[str], facts: str, limit: int) -> list[str]:
    if len(texts) != VARIANTS or len(set(texts)) != VARIANTS:
        refuse(f"The model did not write {VARIANTS} different variants", repr(texts))
    return [checked(text, facts, limit) for text in texts]


def checked_post(copy: PostCopy, facts: str, dimensions: dict[str, str]) -> PostCopy:
    return PostCopy(bluesky=follows(checked(copy.bluesky, facts, LONG_POST), dimensions))


def checked_time(text: str, facts: str, limit: int) -> str:
    line = checked(text, facts, limit)
    if LOSS.search(line):
        refuse("A saved time must read as faster, never as lost", line)
    if BARE_TIME.search(line):
        refuse("A time needs its unit", line)
    return line


def checked_hook(text: str, facts: str, style: str) -> str:
    hook = checked_time(text, facts, HOOK_LIMIT)
    if not PLAYER.search(hook):
        refuse("The hook must say that the AI plays", hook)
    return opens_as(hook, style)


def checked_variant(variant: ShortVariant, facts: str, style: str) -> ShortVariant:
    return ShortVariant(
        title=checked_time(variant.title, facts, TITLE_LIMIT),
        hook=checked_hook(variant.hook, facts, style),
    )


def checked_short(copy: ShortCopy, facts: str, dimensions: dict[str, str]) -> ShortCopy:
    two_variants([variant.hook for variant in copy.variants], facts, HOOK_LIMIT)
    return ShortCopy(
        variants=[checked_variant(variant, facts, dimensions[HOOK]) for variant in copy.variants],
        description=checked(copy.description, facts, DESCRIPTION_LIMIT),
        start=checked_time(copy.start, facts, CAPTION_LIMIT),
        chase=checked_time(copy.chase, facts, CAPTION_LIMIT),
        finish=checked_time(copy.finish, facts, CAPTION_LIMIT),
    )
