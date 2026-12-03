import pytest

from retrospeedlab.games.shared.ram import set_triple, set_word, signed_byte, triple, word
from retrospeedlab.games.windrung import stage
from retrospeedlab.games.windrung.balloon import balloon_point, blocked
from retrospeedlab.games.windrung.codes import CLEAR, COLLAPSE, INTRO, LOST, PLAY
from retrospeedlab.games.windrung.courses import Course, Sky
from retrospeedlab.games.windrung.field import bolt_lit
from retrospeedlab.games.windrung.layout import (
    COURSE_CLOCK,
    DELIVERY,
    GUST_LAYER,
    GUST_SIGN,
    GUST_TIMER,
    LIVES,
    MODE,
    POPS,
    SKY,
    TIMER,
    VELOCITY_X,
    VELOCITY_Y,
)
from retrospeedlab.games.windrung.tuning import (
    BURN,
    DRAFT,
    FAN,
    FIRST_LIVES,
    GUST_FRAMES,
    LOST_FRAMES,
    MOST_VY,
    TILE,
    TIMER_LIMIT,
)
from retrospeedlab.games.windrung.winds import BREEZE, CALM, GALE
from tests.games.windrung.helpers import playing, press, until_play

OPEN_SKY = "." * 20
GROUND = "#" * 20
SETTLE = 90
STILL = (CALM,) * 7


def rows_with(start: str, extra: dict[int, str]) -> tuple[str, ...]:
    rows = [OPEN_SKY] * 13 + [GROUND]
    rows[12] = start
    for row, line in extra.items():
        rows[row] = line
    return tuple(rows)


def arena(monkeypatch: pytest.MonkeyPatch, rows: tuple[str, ...], winds: tuple[int, ...]) -> bytearray:
    course = Course(rows, winds, 0, 0)
    monkeypatch.setattr(stage, "SKIES", (Sky("TEST", (course,) * 3),) * 6)
    return playing()


def test_the_wind_of_the_layer_carries_the_balloon(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S................M.", {}), (CALM,) * 6 + (BREEZE,))
    press(ram, "", SETTLE // 3)

    assert signed_byte(ram, VELOCITY_X) == BREEZE


def test_the_fan_only_nudges_and_cannot_beat_a_breeze(monkeypatch: pytest.MonkeyPatch) -> None:
    calm = arena(monkeypatch, rows_with("........S.........M.", {}), STILL)
    press(calm, "LEFT", SETTLE)
    windy = arena(monkeypatch, rows_with(".......S..........M.", {}), (CALM,) * 6 + (BREEZE,))
    start = balloon_point(windy)[0]
    press(windy, "LEFT", SETTLE)

    assert signed_byte(calm, VELOCITY_X) == -FAN
    assert balloon_point(windy)[0] > start


def test_the_burner_rises_the_vent_sinks_and_both_are_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S................M.", {}), STILL)
    ground = balloon_point(ram)[1]
    press(ram, "A", SETTLE)
    risen = balloon_point(ram)[1]

    assert risen < ground and signed_byte(ram, VELOCITY_Y) == -BURN
    press(ram, "B", SETTLE // 2)
    assert signed_byte(ram, VELOCITY_Y) == BURN <= MOST_VY


def test_rock_stops_the_balloon_without_clipping(monkeypatch: pytest.MonkeyPatch) -> None:
    wall = "....#..............."
    ram = arena(monkeypatch, rows_with(".S..#.............M.", {row: wall for row in range(12)}), (GALE,) * 7)
    for _ in range(SETTLE * 2):
        press(ram, "A", 1)
        assert not blocked(stage.current_course(ram), balloon_point(ram))

    assert balloon_point(ram)[0] < 4 * TILE and ram[MODE] == PLAY


def test_a_thorn_pops_the_balloon_and_costs_a_balloon(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S...^............M.", {}), (CALM,) * 6 + (BREEZE,))
    press(ram, "", SETTLE)

    assert ram[MODE] == LOST and ram[LIVES] == FIRST_LIVES - 1 and ram[POPS] == 1
    press(ram, "", LOST_FRAMES + 1)
    assert ram[MODE] == INTRO and ram[DELIVERY] == 0


def test_a_bolt_pops_only_while_it_strikes(monkeypatch: pytest.MonkeyPatch) -> None:
    bolts = {row: "....z..............." for row in range(4, 12)}
    ram = arena(monkeypatch, rows_with(".S..z.............M.", bolts), (CALM,) * 6 + (BREEZE,))
    course = stage.current_course(ram)
    for _ in range(SETTLE * 3):
        press(ram, "", 1)
        if ram[MODE] == LOST:
            break
        x = balloon_point(ram)[0]
        assert not (abs(x - (4 * TILE + TILE // 2)) < TILE // 2 and bolt_lit(course, 4, word(ram, COURSE_CLOCK)))

    assert ram[MODE] == LOST


def test_a_gull_pops_the_balloon(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S...g............M.", {}), (CALM,) * 6 + (BREEZE,))
    press(ram, "", SETTLE * 2)

    assert ram[MODE] == LOST


def test_the_mailbox_takes_the_letter_only_on_touch(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S.M................", {}), STILL)
    press(ram, "", SETTLE)
    assert ram[MODE] == PLAY
    for _ in range(SETTLE):
        press(ram, "RIGHT", 1)
        if ram[MODE] != PLAY:
            break

    assert ram[MODE] == CLEAR and abs(balloon_point(ram)[0] - (3 * TILE + TILE // 2)) < TILE


def test_an_updraft_lifts_and_a_downdraft_presses(monkeypatch: pytest.MonkeyPatch) -> None:
    updraft = {row: ".u.................." for row in range(2, 12)}
    lifted = arena(monkeypatch, rows_with(".S.........M........", updraft), STILL)
    press(lifted, "A", SETTLE // 3)
    press(lifted, "", SETTLE)
    downdraft = {row: ".d.................." for row in range(2, 12)}
    pressed = arena(monkeypatch, rows_with(".S.........M........", downdraft), STILL)
    press(pressed, "A", SETTLE)

    assert signed_byte(lifted, VELOCITY_Y) == -DRAFT
    assert signed_byte(pressed, VELOCITY_Y) == DRAFT - BURN


def test_a_gust_pushes_its_layer_from_the_ram_roll(monkeypatch: pytest.MonkeyPatch) -> None:
    course = Course(rows_with("........S.........M.", {}), STILL, 0, BREEZE)
    monkeypatch.setattr(stage, "SKIES", (Sky("TEST", (course,) * 3),) * 6)
    ram = playing()
    ram[GUST_LAYER], ram[GUST_SIGN], ram[GUST_TIMER] = 6, 1, GUST_FRAMES
    press(ram, "", SETTLE // 3)

    assert signed_byte(ram, VELOCITY_X) > 0


def test_the_last_balloon_grounds_the_sky_and_it_starts_over(monkeypatch: pytest.MonkeyPatch) -> None:
    ram = arena(monkeypatch, rows_with(".S...^............M.", {}), (CALM,) * 6 + (BREEZE,))
    ram[SKY], ram[DELIVERY], ram[LIVES] = 2, 2, 1
    press(ram, "", SETTLE)
    assert ram[MODE] == LOST
    press(ram, "", LOST_FRAMES + 1)
    assert ram[MODE] == COLLAPSE
    until_play(ram)

    assert (ram[SKY], ram[DELIVERY], ram[LIVES]) == (2, 0, FIRST_LIVES)


def test_the_clock_and_counters_never_overflow() -> None:
    ram = playing()
    set_triple(ram, TIMER, TIMER_LIMIT)
    set_word(ram, COURSE_CLOCK, 0xFFFF)
    press(ram, "", 2)

    assert triple(ram, TIMER) == TIMER_LIMIT and ram[MODE] == PLAY
