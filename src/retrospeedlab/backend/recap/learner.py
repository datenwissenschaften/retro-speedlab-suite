from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from random import Random

from .model import RecapPost
from .sections import BEST, CLOSER, HUMANS, LAB, LEVEL, RIVALRY, RUN

BULLETS, STORY = "bullets", "story"
EMOJI, PLAIN = "emoji", "plain"
FORMS = (BULLETS, STORY)
EMOJI_USES = (EMOJI, PLAIN)
HOURS = (16, 18, 20)
MAX_SECTIONS = 4
PRIOR_POSTS = 5
EVEN_PRIOR = 1.0
EDITORIAL = {LEVEL: 3.0, BEST: 2.5, HUMANS: 2.0, RUN: 2.0, LAB: 1.5, CLOSER: 1.0, RIVALRY: 1.0}
CHANCE = Random()
SEPARATOR = "-"
MIN_PARTS = 3

Scores = defaultdict[str, list[int]]


@dataclass(slots=True, frozen=True)
class Variant:
    sections: tuple[str, ...]
    form: str
    emoji: str


def credited(posts: list[RecapPost], arms: Callable[[RecapPost], Iterable[str]]) -> Scores:
    scores: Scores = defaultdict(list)
    for post in posts:
        if post.score is None:
            raise ValueError(f"The recap {post.message} is not measured yet")
        for arm in arms(post):
            scores[arm].append(post.score)
    return scores


def draw(prior: float, scores: list[int], rng: Random) -> float:
    return rng.gammavariate(PRIOR_POSTS * prior + sum(scores), 1 / (PRIOR_POSTS + len(scores)))


def ranked(priors: dict[str, float], scores: Scores, rng: Random) -> list[str]:
    drawn = {arm: draw(prior, scores[arm], rng) for arm, prior in priors.items()}
    return sorted(drawn, key=drawn.__getitem__, reverse=True)


def even(arms: Iterable[str]) -> dict[str, float]:
    return dict.fromkeys(arms, EVEN_PRIOR)


def chosen_variant(posts: list[RecapPost], kinds: list[str], rng: Random) -> Variant:
    order = ranked({kind: EDITORIAL[kind] for kind in kinds}, credited(posts, lambda post: post.sections), rng)
    form = ranked(even(FORMS), credited(posts, lambda post: [post.form]), rng)[0]
    emoji = ranked(even(EMOJI_USES), credited(posts, lambda post: [post.emoji]), rng)[0]
    return Variant(tuple(order[:MAX_SECTIONS]), form, emoji)


def followed(content: str | None, kinds: list[str]) -> Variant | None:
    parts = [] if content is None else content.split(SEPARATOR)
    if len(parts) < MIN_PARTS:
        return None
    form, emoji, *sections = parts
    if form not in FORMS or emoji not in EMOJI_USES or not set(sections) <= set(kinds):
        return None
    return Variant(tuple(sections), form, emoji)


def chosen_hour(posts: list[RecapPost], rng: Random) -> int:
    hours = even(str(hour) for hour in HOURS)
    return int(ranked(hours, credited(posts, lambda post: [str(post.hour)]), rng)[0])
