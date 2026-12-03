from datetime import UTC, datetime

import pytest

from retrospeedlab.docs_site.cells import Bar, Pill, bar, pill
from retrospeedlab.docs_site.labels import (
    age_label,
    bytes_label,
    compact_label,
    duration_label,
    fixed,
    game_title,
    sentence_case,
    share_label,
)

NOW = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text)


def test_the_number_labels_format_sizes_durations_ages_large_counts_and_shares_for_people() -> None:
    assert bytes_label(0) == "0 B"
    assert bytes_label(1536) == "1.5 KB"
    assert bytes_label(3 * 1024**3) == "3.0 GB"
    assert duration_label(8.42) == "8.4 s"
    assert duration_label(135) == "2 min"
    assert duration_label(6255) == "1 h 44 min"
    assert age_label(at("2026-11-15T11:59:50Z"), NOW) == "just now"
    assert age_label(at("2026-11-15T11:48:00Z"), NOW) == "12 min ago"
    assert age_label(at("2026-11-15T07:00:00Z"), NOW) == "5 h ago"
    assert age_label(at("2026-11-12T12:00:00Z"), NOW) == "3 d ago"
    assert compact_label(3_061_971) == "3.1M"
    assert compact_label(113) == "113"
    assert compact_label(999_950) == "1M"
    assert share_label(0.6816) == "68.2%"


def test_fixed_digits_round_halves_up_like_the_browser() -> None:
    assert fixed(5.25, 1) == "5.3"
    assert fixed(0.25, 1) == "0.3"
    assert fixed(2, 2) == "2.00"


def test_games_are_named_by_their_title_and_experiments_in_plain_words() -> None:
    assert game_title({"comet_courier": "Pip Express"}, "comet_courier") == "Pip Express"
    assert game_title({}, "retired_game") == "retired_game"
    assert sentence_case("holdout_home_games") == "Holdout home games"


def test_verdicts_and_states_become_toned_pills_with_plain_words() -> None:
    assert pill("better") == Pill("better", "good")
    assert pill("sample ratio mismatch").tone == "bad"
    assert pill("not enough data yet").tone == "waiting"
    assert pill("success") == Pill("succeeded", "good")
    assert pill("deployed") == Pill("shipped", "good")
    with pytest.raises(ValueError, match='No tone for the state "unheard of"'):
        pill("unheard of")


def test_a_bar_scales_to_the_largest_value_of_its_column() -> None:
    assert bar("50", 50, 200) == Bar("50", 0.25)
    assert bar("0", 0, 0).share == 0
