from collections import Counter
from datetime import datetime

import pytest

from retrospeedlab.runner.game_config import Slot
from retrospeedlab.runner.rotation import BEST_RUNS, schedule, searched, searched_seconds, slot, turn_lineup
from retrospeedlab.runner.settings import CONFIG, RunnerSettings, load_settings

GAMES = ["a", "b", "c", "d"]
SLOTS = 3
TURN_SECONDS = 2 * 60 * 60
HOUR_SECONDS = 60 * 60
POLICY_SLOTS = 1


def one_policy_slot() -> RunnerSettings:
    return load_settings(CONFIG).model_copy(update={"policy_slots": POLICY_SLOTS})


def collection(size: int) -> list[str]:
    return [f"game_{number}" for number in range(1, size + 1)]


def test_each_turn_moves_every_slot_on_by_one_position_of_the_games_and_best_runs() -> None:
    assert [turn_lineup(GAMES, turn, SLOTS)[0] for turn in range(6)] == ["a", "b", "c", "d", BEST_RUNS, "a"]
    assert turn_lineup(GAMES, 3, SLOTS) == ["d", BEST_RUNS, "a"]
    assert searched(turn_lineup(GAMES, 3, SLOTS)) == ["d", "a"]


def test_more_slots_than_games_fail_fast() -> None:
    with pytest.raises(ValueError, match="5 slots"):
        turn_lineup(GAMES, 0, 5)


@pytest.mark.parametrize("size", [9, 12, 24])
def test_a_cycle_streams_every_game_once_and_best_runs_once_after_the_last_game(size: int) -> None:
    slugs = collection(size)
    turns = schedule(slugs, 0, SLOTS, TURN_SECONDS)

    assert len(turns) == size + 1
    assert [turn.games[0] for turn in turns[:size]] == slugs
    assert [turn.best_runs for turn in turns] == [False] * size + [True]
    assert turns[size].games == slugs[:2]


@pytest.mark.parametrize("size", [9, 12, 24])
def test_every_game_searches_equally_long_in_every_cycle(size: int) -> None:
    slugs = collection(size)
    for first in range(size + 1):
        searches = Counter(game for turn in schedule(slugs, first, SLOTS, TURN_SECONDS) for game in turn.games)
        assert searches == dict.fromkeys(slugs, SLOTS)


def test_with_24_games_the_cycle_lasts_50_hours_so_each_game_airs_2_hours_later_every_cycle() -> None:
    slugs = collection(24)
    first, second = schedule(slugs, 0, SLOTS, TURN_SECONDS)[0], schedule(slugs, 25, SLOTS, TURN_SECONDS)[0]
    later = datetime.fromisoformat(second.starts_at) - datetime.fromisoformat(first.starts_at)

    assert first.games[0] == second.games[0] == "game_1"
    assert later.total_seconds() == 50 * HOUR_SECONDS
    assert later.total_seconds() % (24 * HOUR_SECONDS) == 2 * HOUR_SECONDS


def test_a_schedule_starts_with_the_current_turn_on_the_clock() -> None:
    first = schedule(GAMES, 245_000, SLOTS, TURN_SECONDS)[0]

    assert (first.starts_at, first.ends_at) == ("2025-11-24T16:00:00+00:00", "2025-11-24T18:00:00+00:00")


def test_the_first_slot_streams_the_policy_slots_train_and_games_off_turn_neither() -> None:
    settings = one_policy_slot()
    lineup = turn_lineup(GAMES, 1, SLOTS)
    assert [slot(settings, lineup, "b", game) for game in GAMES] == [
        Slot(featured=False, policy=False),
        Slot(featured=True, policy=True),
        Slot(featured=False, policy=False),
        Slot(featured=False, policy=False),
    ]


def test_a_featured_later_slot_streams_while_the_policy_slots_stay_by_position() -> None:
    settings = one_policy_slot()
    lineup = turn_lineup(GAMES, 1, SLOTS)
    assert [slot(settings, lineup, "d", game) for game in GAMES] == [
        Slot(featured=False, policy=False),
        Slot(featured=False, policy=True),
        Slot(featured=False, policy=False),
        Slot(featured=True, policy=False),
    ]


def test_during_best_runs_no_game_streams_or_trains_the_policy_while_the_next_games_search() -> None:
    settings = one_policy_slot()
    lineup = turn_lineup(GAMES, 4, SLOTS)
    assert lineup == [BEST_RUNS, "a", "b"]
    assert [slot(settings, lineup, BEST_RUNS, game) for game in GAMES] == [
        Slot(featured=False, policy=False),
        Slot(featured=False, policy=False),
        Slot(featured=False, policy=False),
        Slot(featured=False, policy=False),
    ]


def test_search_time_counts_only_the_turns_a_game_is_in_the_lineup() -> None:
    since = 0.5 * TURN_SECONDS
    now = 5.25 * TURN_SECONDS
    assert searched_seconds(GAMES, "a", SLOTS, TURN_SECONDS, since, now) == 2.75 * TURN_SECONDS
    assert searched_seconds(GAMES, "d", SLOTS, TURN_SECONDS, since, now) == 3 * TURN_SECONDS
