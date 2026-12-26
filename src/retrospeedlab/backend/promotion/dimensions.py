import re

from ..narration.line import refuse, writing_limit

HOOK = "hook"
LENGTH = "length"
MEDIA = "media"
TAGS = "tags"
CTA = "cta"
ENDING = "ending"
NUMBER_FIRST = "number"
QUESTION = "question"
VIDEO = "video"
IMAGE = "image"
LINK = "link"
SHORT_POST = 120
LONG_POST = 220
HOOKS = {
    NUMBER_FIRST: "Open with the headline number from the facts: the very first characters are that number.",
    QUESTION: "Open with a short question about the result: the first sentence ends with a question mark.",
    "challenge": "Open by daring the reader to beat the result.",
}
LENGTHS = {
    "short": f"At most {writing_limit(SHORT_POST)} characters.",
    "long": f"Between {SHORT_POST + 20} and {writing_limit(LONG_POST)} characters.",
}
LIMITS = {"short": range(1, SHORT_POST + 1), "long": range(SHORT_POST + 1, LONG_POST + 1)}
CTAS = {
    "watch": "End by inviting the reader to watch the AI live on Twitch.",
    "race": "End by inviting the reader to race the AI, free in the browser, at the link.",
    "beat": "End by daring the reader to beat the AI's time, free in the browser, at the link.",
    "none": "End on the result, with no call to action.",
}
TAG_SETS = {
    "core": ("speedrun", "gamedev"),
    "wide": ("speedrun", "gamedev", "pixelart", "indiedev"),
    "none": (),
}
ENDINGS = {"beat": "Beat the AI · Play free", "race": "Race the AI · Play free"}
DIMENSIONS = (HOOK, LENGTH, MEDIA, TAGS, CTA, ENDING)
SEPARATOR = "-"
FIRST_SENTENCE = re.compile(r"^.*?[.?!](?=\s|$)")


def choices(has_video: bool) -> dict[str, tuple[str, ...]]:
    media = (VIDEO, IMAGE, LINK) if has_video else (IMAGE, LINK)
    return {HOOK: tuple(HOOKS), LENGTH: tuple(LENGTHS), MEDIA: media, TAGS: tuple(TAG_SETS), CTA: tuple(CTAS)}


SHORT_CHOICES = {HOOK: tuple(HOOKS), ENDING: tuple(ENDINGS)}
# a story Short's hook is the game's own line, so only its end card is tested
STORY_CHOICES = {ENDING: tuple(ENDINGS)}


def instructions(dimensions: dict[str, str]) -> str:
    return "\n".join(
        f"- {rule}" for rule in (HOOKS[dimensions[HOOK]], LENGTHS[dimensions[LENGTH]], CTAS[dimensions[CTA]])
    )


def opens_with_question(text: str) -> bool:
    first = FIRST_SENTENCE.match(text)
    return (first.group(0) if first is not None else text).endswith("?")


def opens_as(text: str, hook: str) -> str:
    if hook == NUMBER_FIRST and not text[0].isdigit():
        refuse("A number-first text must open with the number", text)
    if hook == QUESTION and not opens_with_question(text):
        refuse("A question text must open with a question", text)
    return text


def follows(text: str, dimensions: dict[str, str]) -> str:
    limits = LIMITS[dimensions[LENGTH]]
    if len(text) not in limits:
        refuse(f"A {dimensions[LENGTH]} post has {limits.start} to {limits.stop - 1} characters, not {len(text)}", text)
    return opens_as(text, dimensions[HOOK])
