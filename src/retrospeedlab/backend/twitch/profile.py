import re
from dataclasses import dataclass

CATEGORIES = {
    "retro": "Retro",
    "science": "Science & Technology",
    "gamedev": "Software and Game Development",
    "demos": "Games + Demos",
}
TITLES = {
    "hunt": "AI hunts the fastest {game} run, live | {collection} by RetroSpeedLab",
    "challenge": "Can you beat this AI at {game}? Live TAS | {collection} by RetroSpeedLab",
    "proof": "AI vs {game}: live speedrun search, every frame proven | {collection} by RetroSpeedLab",
}
CATEGORY_TAGS = {
    "retro": ("8bit", "PixelArt", "Chiptune", "IndieGame"),
    "science": ("MachineLearning", "ReinforcementLearning", "ArtificialIntelligence", "Science"),
    "gamedev": ("GameDev", "Programming", "MachineLearning", "IndieDev"),
    "demos": ("IndieGame", "Homebrew", "8bit", "Demo"),
}
MAX_TAGS = 10
TAG = re.compile(r"[A-Za-z0-9]{1,25}")
BIO_LIMIT = 300
TITLE_LIMIT = 140
ELLIPSIS = "…"
BIO = (
    "An AI speedruns 8-bit games designed by an AI, live around the clock. It tries millions of inputs on save "
    "states, keeps the fastest route and replays the whole run frame-exact from power-on. Three games are searched "
    "at once and take turns on stream."
)
if len(BIO) > BIO_LIMIT:
    raise ValueError(f"The Twitch bio template is longer than {BIO_LIMIT} characters")


def channel_tags(collection: str, category_tags: tuple[str, ...]) -> list[str]:
    tags = ["AI", "Speedrun", "TAS", collection, "RetroGaming", "English", *category_tags]
    if len(tags) > MAX_TAGS or len(set(tags)) < len(tags) or not all(TAG.fullmatch(tag) for tag in tags):
        raise ValueError(f"Twitch takes at most {MAX_TAGS} distinct tags of 1 to 25 letters or digits, not {tags}")
    return tags


def channel_bio(title: str, category: str) -> str:
    bio = f"{BIO} Now: {title}, {category}."
    if len(bio) <= BIO_LIMIT:
        return bio
    return bio[: BIO_LIMIT - len(ELLIPSIS)].rsplit(" ", 1)[0] + ELLIPSIS


@dataclass(frozen=True, slots=True)
class ChannelArm:
    category: str
    title: str
    tags: tuple[str, ...]


CHANNEL_ARMS = {
    f"{category_key}_{title_key}": ChannelArm(category, title, CATEGORY_TAGS[category_key])
    for category_key, category in CATEGORIES.items()
    for title_key, title in TITLES.items()
}


def channel_title(template: str, game: str, collection: str) -> str:
    title = template.format(game=game, collection=collection)
    if len(title) > TITLE_LIMIT:
        raise ValueError(f"Twitch takes titles of at most {TITLE_LIMIT} characters, not {title!r}")
    return title
