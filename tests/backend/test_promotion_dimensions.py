import shutil
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.engagement.promotion import draft_dimensions
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import CONTENT_RANKING, VARIANT_SCORES
from retrospeedlab.backend.promotion.dimensions import (
    DIMENSIONS,
    HOOK,
    MEDIA,
    SEPARATOR,
    SHORT_CHOICES,
    VIDEO,
    choices,
)
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE

from .test_engagement import switched_on, written

NOW = datetime(2026, 11, 17, 20, tzinfo=UTC)
HOOKS = choices(True)[HOOK]
UNITS = [f"record:comet_courier:{number}" for number in range(400)]
KIND = "record"
HOURS = [NOW + timedelta(hours=hour) for hour in range(200)]
SCORED = ("question", "long", "image", "wide", "race")


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    yield
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()


def hook_ranking(posts: float, shares: tuple[float, ...], intervals: tuple[tuple[float, float], ...]) -> None:
    rows = [
        {
            "surface": f"bluesky_{HOOK}",
            "item": hook,
            "exposures": posts / len(HOOKS),
            "share": share,
            "lower": lower,
            "upper": upper,
            "sampled_rank": rank + 1,
            "computed_at": NOW - timedelta(minutes=30),
        }
        for rank, (hook, share, (lower, upper)) in enumerate(zip(HOOKS, shares, intervals, strict=True))
    ]
    written(CONTENT_RANKING, rows)


def hooks(units: list[str]) -> Counter[str]:
    return Counter(draft_dimensions(switched_on(), BLUESKY, KIND, {HOOK: HOOKS}, unit, NOW)[HOOK] for unit in units)


def test_every_dimension_is_drawn_and_video_only_when_there_is_one() -> None:
    drawn = draft_dimensions(switched_on(), BLUESKY, KIND, choices(False), UNITS[0], NOW)
    assert set(drawn) == set(choices(True)) and drawn[MEDIA] != VIDEO
    assert draft_dimensions(switched_on(), BLUESKY, KIND, choices(False), UNITS[0], NOW) == drawn
    assert VIDEO not in choices(False)[MEDIA]


def test_without_a_ranking_or_with_too_few_posts_every_value_is_tried() -> None:
    assert set(hooks(UNITS)) == set(HOOKS)
    hook_ranking(3, (0.1, 0.1, 0.8), ((0, 1), (0, 1), (0, 1)))
    assert min(hooks(UNITS).values()) > len(UNITS) / 6


def test_the_engaging_value_is_favoured_and_the_others_still_explored() -> None:
    hook_ranking(30, (0.1, 0.1, 0.8), ((1, 4), (1, 4), (2, 6)))
    chosen = hooks(UNITS)
    assert chosen[HOOKS[2]] > 1.5 * chosen[HOOKS[0]] > 0


def test_a_value_that_clearly_loses_is_retired() -> None:
    hook_ranking(30, (0.05, 0.45, 0.5), ((0.1, 0.5), (2, 6), (2, 6)))
    chosen = hooks(UNITS)
    assert chosen[HOOKS[0]] == 0 and chosen[HOOKS[1]] > 0 and chosen[HOOKS[2]] > 0


def scored(content: str) -> None:
    written(VARIANT_SCORES, [{"campaign": KIND, "content": content, "share": 1.0, "computed_at": NOW}])


def followed_hours(channel: str, offered: dict[str, tuple[str, ...]], content: str) -> int:
    drawn = [draft_dimensions(switched_on(), channel, KIND, offered, UNITS[0], hour) for hour in HOURS]
    return sum(
        SEPARATOR.join(dimensions[name] for name in DIMENSIONS if name in dimensions) == content for dimensions in drawn
    )


def test_a_scored_post_variant_is_followed_and_one_hour_in_five_leaves_a_new_idea() -> None:
    scored(SEPARATOR.join(SCORED))
    share = followed_hours(BLUESKY, choices(False), SEPARATOR.join(SCORED)) / len(HOURS)
    assert 1 - switched_on().featured_floor - 0.1 < share < 1 - switched_on().featured_floor + 0.1


def test_a_scored_short_variant_is_followed() -> None:
    scored("question-race")
    assert followed_hours(YOUTUBE, SHORT_CHOICES, "question-race") > len(HOURS) / 2


def test_a_scored_variant_outside_todays_choices_leaves_the_pick_to_the_learner() -> None:
    unscored = [draft_dimensions(switched_on(), BLUESKY, KIND, choices(False), UNITS[0], hour) for hour in HOURS]
    scored(SEPARATOR.join((*SCORED[:2], VIDEO, *SCORED[3:])))
    assert [
        draft_dimensions(switched_on(), BLUESKY, KIND, choices(False), UNITS[0], hour) for hour in HOURS
    ] == unscored
