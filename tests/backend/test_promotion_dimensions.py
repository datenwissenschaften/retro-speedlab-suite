import shutil
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.engagement.promotion import draft_dimensions
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import CONTENT_RANKING
from retrospeedlab.backend.promotion.dimensions import HOOK, MEDIA, VIDEO, choices
from retrospeedlab.backend.promotion.settings import BLUESKY

from .test_engagement import switched_on, written

NOW = datetime(2026, 11, 17, 20, tzinfo=UTC)
HOOKS = choices(True)[HOOK]
UNITS = [f"record:comet_courier:{number}" for number in range(400)]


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
    return Counter(draft_dimensions(switched_on(), BLUESKY, {HOOK: HOOKS}, unit, NOW)[HOOK] for unit in units)


def test_every_dimension_is_drawn_and_video_only_when_there_is_one() -> None:
    drawn = draft_dimensions(switched_on(), BLUESKY, choices(False), UNITS[0], NOW)
    assert set(drawn) == set(choices(True)) and drawn[MEDIA] != VIDEO
    assert draft_dimensions(switched_on(), BLUESKY, choices(False), UNITS[0], NOW) == drawn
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
