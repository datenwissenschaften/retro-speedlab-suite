from pathlib import Path

import httpx
import pytest
import respx

from retrospeedlab.maintainer import ratings
from retrospeedlab.maintainer.ratings import CATEGORIES, MIN_RATINGS, rating_tasks

API = "https://api.example.com"
PLAIN = "Gameplay is unchanged, so every run replays frame for frame."


def scores(low: str, low_mean: float) -> dict[str, float]:
    return {category: low_mean if category == low else 4.0 for category in CATEGORIES}


def summary(version: str, count: int, means: dict[str, float]) -> dict[str, object]:
    return {"version": version, "ratings": count, "means": means}


def changelog(folder: Path, slug: str, notes: dict[str, str]) -> None:
    (folder / slug).mkdir(parents=True, exist_ok=True)
    sections = "\n\n".join(f"## {version}\n\n- {line}" for version, line in notes.items())
    (folder / slug / "CHANGELOG.md").write_text(f"# Changelog\n\n{sections}\n", encoding="utf-8")


def served(mock: respx.MockRouter, games: dict[str, tuple[str, list[dict[str, object]]]]) -> None:
    listed = [{"slug": slug, "version": version} for slug, (version, _) in games.items()]
    mock.get(f"{API}/games").mock(return_value=httpx.Response(200, json=listed))
    for slug, (_, versions) in games.items():
        mock.get(f"{API}/games/{slug}/ratings").mock(return_value=httpx.Response(200, json=versions))


@respx.mock
def test_a_game_whose_weakest_category_lies_half_a_star_below_the_collection_starts_one_improvement(
    tmp_path: Path,
) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.1": PLAIN})
    changelog(tmp_path, "windrung", {"2.0.0": PLAIN})
    served(
        respx.mock,
        {
            "hushbeat": ("1.0.1", [summary("1.0.1", MIN_RATINGS, scores("sound", 3.0))]),
            "windrung": ("2.0.0", [summary("2.0.0", MIN_RATINGS * 3, scores("sound", 4.2))]),
        },
    )

    tasks = rating_tasks(API, tmp_path)

    assert tasks == [
        {"game": "hushbeat", "task": "improve", "category": "sound", "mean": 3.0, "collection": 3.9, "ratings": 30}
    ]


@respx.mock
def test_too_few_ratings_or_a_small_gap_start_nothing(tmp_path: Path) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.1": PLAIN})
    changelog(tmp_path, "windrung", {"2.0.0": PLAIN})
    served(
        respx.mock,
        {
            "hushbeat": ("1.0.1", [summary("1.0.1", MIN_RATINGS - 1, scores("sound", 1.0))]),
            "windrung": ("2.0.0", [summary("2.0.0", MIN_RATINGS, scores("fun", 3.8))]),
        },
    )

    assert rating_tasks(API, tmp_path) == []


@respx.mock
def test_an_improvement_waits_for_its_ratings_before_the_next_one_starts(tmp_path: Path) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.2": "Ratings: Sound, clearer hit and pickup effects", "1.0.1": PLAIN})
    changelog(tmp_path, "windrung", {"2.0.0": PLAIN})
    served(
        respx.mock,
        {
            "hushbeat": (
                "1.0.2",
                [
                    summary("1.0.1", MIN_RATINGS, scores("sound", 3.0)),
                    summary("1.0.2", MIN_RATINGS - 1, scores("graphics", 2.0)),
                ],
            ),
            "windrung": ("2.0.0", [summary("2.0.0", MIN_RATINGS * 3, scores("sound", 4.2))]),
        },
    )

    assert rating_tasks(API, tmp_path) == []


@respx.mock
def test_a_category_the_improvement_made_worse_is_restored_in_the_next_patch(tmp_path: Path) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.2": "Ratings: Sound, clearer hit and pickup effects", "1.0.1": PLAIN})
    served(
        respx.mock,
        {
            "hushbeat": (
                "1.0.2",
                [
                    summary("1.0.1", MIN_RATINGS, scores("sound", 3.0)),
                    summary("1.0.2", MIN_RATINGS, scores("sound", 2.5)),
                ],
            )
        },
    )

    assert rating_tasks(API, tmp_path) == [
        {"game": "hushbeat", "task": "restore", "category": "sound", "mean": 2.5, "before": "1.0.1", "was": 3.0}
    ]


@respx.mock
def test_an_improvement_that_held_lets_the_next_weakest_category_go_next(tmp_path: Path) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.2": "Ratings: Sound, a brighter theme", "1.0.1": PLAIN})
    changelog(tmp_path, "windrung", {"2.0.0": PLAIN})
    served(
        respx.mock,
        {
            "hushbeat": (
                "1.0.2",
                [
                    summary("1.0.1", MIN_RATINGS, scores("sound", 3.0)),
                    summary("1.0.2", MIN_RATINGS, scores("fun", 2.9)),
                ],
            ),
            "windrung": ("2.0.0", [summary("2.0.0", MIN_RATINGS, scores("sound", 4.0))]),
        },
    )

    assert [(task["task"], task["category"]) for task in rating_tasks(API, tmp_path)] == [("improve", "fun")]


@respx.mock
def test_an_unreachable_api_leaves_the_ratings_out_of_the_run(tmp_path: Path) -> None:
    respx.get(f"{API}/games").mock(side_effect=httpx.ConnectError("down"))

    assert rating_tasks(API, tmp_path) == [{"unavailable": "The ratings could not be read: ConnectError('down')"}]


def test_a_changelog_names_at_most_one_known_category(tmp_path: Path) -> None:
    changelog(tmp_path, "hushbeat", {"1.0.2": "Ratings: Mood, a new theme"})

    with pytest.raises(ValueError, match="Mood"):
        ratings.improved(tmp_path, "hushbeat", "1.0.2")
