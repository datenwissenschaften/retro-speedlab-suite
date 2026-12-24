import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
from repo_steward.state import loaded, saved

SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
TIMEOUT_SECONDS = 30.0
TOPICS_FILE = "topics.json"
# one draft in five keeps a topic of the writer's own choice
SERENDIPITY = 0.2
FREE_TOPIC = "Pick a topic none of the articles below has covered."


@dataclass(slots=True, frozen=True)
class Topic:
    name: str
    query: str


TOPICS = (
    Topic("How an AI speedruns 8-bit games with tree search", "ai speedrun"),
    Topic("Training PPO on an 8-bit console", "ppo atari games"),
    Topic("Building 24 games with Claude", "make a game with claude code"),
    Topic("Proving a tool-assisted speedrun frame-exact from power-on", "tas speedrun"),
)

Suggest = Callable[[str], list[str]]


# the queries people type after the topic's words, the free demand signal Google's autocomplete gives
def suggestions(query: str) -> list[str]:
    response = httpx.get(SUGGEST_URL, params={"client": "firefox", "q": query}, timeout=TIMEOUT_SECONDS)
    return [str(text) for text in response.raise_for_status().json()[1]]


# each drafted article's slug with its search topic, or None for the writer's own pick: the experiment's arms
def drafted(folder: Path) -> dict[str, str | None]:
    return loaded(
        folder / TOPICS_FILE,
        lambda document: {str(slug): None if name is None else str(name) for slug, name in document.items()},
        dict[str, str | None](),
    )


def covered(folder: Path) -> list[str]:
    return [name for name in drafted(folder).values() if name is not None]


def arms(folder: Path) -> dict[str, str]:
    return {slug: "own" if name is None else "search" for slug, name in drafted(folder).items()}


def searched_topic(folder: Path, draw: float, suggest: Suggest) -> tuple[Topic, list[str]] | None:
    done = covered(folder)
    open_topics = [topic for topic in TOPICS if topic.name not in done]
    if draw < SERENDIPITY or not open_topics:
        return None
    return max(((topic, suggest(topic.query)) for topic in open_topics), key=lambda pair: len(pair[1]))


def topic_text(picked: tuple[Topic, list[str]] | None) -> str:
    if picked is None:
        return FREE_TOPIC
    topic, searched = picked
    queries = "; ".join(searched) or topic.query
    return (
        f"Write about this topic: {topic.name}. Readers search for it as: {queries}. Use their words in the title, "
        "the description and the first paragraph, and tell it through RetroSpeedLab's own story."
    )


def record(folder: Path, slug: str, topic: Topic | None) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    saved(folder / TOPICS_FILE, json.dumps({**drafted(folder), slug: None if topic is None else topic.name}))
