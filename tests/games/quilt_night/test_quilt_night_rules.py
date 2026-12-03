import re

from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.cloth import Point, on_seam
from retrospeedlab.games.quilt_night.codes import (
    CLEAR,
    DOWN,
    EMPTY,
    FINALE,
    FRAYED,
    INTRO,
    LOST,
    MOTH,
    PLAY,
    QUEEN,
    RIGHT,
    SNIPPED,
    UNPICKED,
    UNRAVEL,
    WIN,
)
from retrospeedlab.games.quilt_night.fliers import live_fliers, place_flier
from retrospeedlab.games.quilt_night.layout import (
    CATCHES,
    DEATH,
    FLIER_KIND,
    LEVEL,
    LIVES,
    MODE,
    QUILT_SPLITS,
    SAFE_TIMER,
    SEWN,
    SOUND_EVENTS,
    SPLIT_SIZE,
    STITCHING,
    TIMER,
)
from retrospeedlab.games.quilt_night.needle import needle_point, place_needle
from retrospeedlab.games.quilt_night.quilt import Flier
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN, LAST_QUILT
from retrospeedlab.games.quilt_night.stitch import steps_used
from retrospeedlab.games.quilt_night.tuning import CELLS, FIRST_LIVES, MOST_LIVES, PERCENT, START_POINT
from retrospeedlab.games.shared.ram import triple, word
from tests.games.quilt_night.helpers import NOTHING, full_run, playing, press
from tests.games.quilt_night.pilot import Plan, simulate, stitch_path

SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")
CORNER: Point = (0, 40)
CORNER_LEGS = ((RIGHT, 8), (DOWN, 20))
CORNER_CELLS = 64
SHORTEST_RUN = (4 * 60 + 30) * 60
LONGEST_RUN = (5 * 60 + 30) * 60
LONG_HOLD = 400
NINE_PATCH, LONE_STAR = 2, 6
STILL_LIMIT = 600
SPOOL_FRAMES = 125
PIN_FRAMES = 80


def quiet(level: int) -> bytearray:
    ram = playing(level)
    for base in live_fliers(ram):
        ram[base + FLIER_KIND] = 0
    return ram


def stitched(ram: bytearray, start: Point, legs: tuple[tuple[int, int], ...]) -> bytearray | None:
    place_needle(ram, start)
    path = stitch_path(ram, start, legs, CAMPAIGN[ram[LEVEL]].spool)
    assert path is not None
    outcome = simulate(ram, Plan((start,), path, 0))
    return None if outcome is None else outcome[1]


def held_until(ram: bytearray, names: str, done: int, frames: int) -> int:
    seen = 0
    for _ in range(frames):
        press(ram, names, 1)
        seen |= word(ram, SOUND_EVENTS)
        if ram[MODE] == done:
            break
    return seen


def test_the_cartridge_follows_the_console_contract() -> None:
    assert cartridge.TITLE == "Quilt Night"
    assert SEMANTIC_VERSION.fullmatch(cartridge.VERSION)
    assert cartridge.RAM_SIZE == 2048


def test_a_stitch_across_a_corner_sews_the_smaller_piece() -> None:
    ram = quiet(0)
    after = stitched(ram, CORNER, CORNER_LEGS)
    assert after is not None
    assert word(after, SEWN) == CORNER_CELLS and not after[STITCHING]
    assert on_seam(after, needle_point(after))


def test_the_spool_runs_out_and_b_reels_the_thread_back() -> None:
    ram = quiet(0)
    start = needle_point(ram)
    heard = held_until(ram, "A+UP", LOST, SPOOL_FRAMES)
    assert ram[STITCHING] and steps_used(ram) == CAMPAIGN[0].spool and heard & EMPTY
    press(ram, "B", LONG_HOLD)
    assert not ram[STITCHING] and needle_point(ram) == start and ram[MODE] == PLAY


def test_standing_still_mid_stitch_lets_it_fray() -> None:
    ram = quiet(0)
    press(ram, "A+UP", 24)
    assert ram[STITCHING]
    for _ in range(STILL_LIMIT):
        if ram[MODE] == LOST:
            break
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == LOST and ram[DEATH] == FRAYED and ram[LIVES] == FIRST_LIVES - 1
    assert not ram[STITCHING]


def test_a_moth_on_the_thread_unpicks_it() -> None:
    ram = quiet(0)
    start = needle_point(ram)
    press(ram, "A+UP", 40)
    place_flier(ram, 0, Flier(MOTH, start[0] * 4 + 12, start[1] * 4 - 12, 8, 16))
    held_until(ram, "A+UP", LOST, LONG_HOLD)
    assert ram[MODE] == LOST and ram[DEATH] == UNPICKED and needle_point(ram) == start


def test_snips_cut_a_needle_resting_on_their_seam() -> None:
    ram = quiet(1)
    place_needle(ram, (6, 0))
    ram[SAFE_TIMER] = 0
    held_until(ram, "", LOST, LONG_HOLD)
    assert ram[MODE] == LOST and ram[DEATH] == SNIPPED


def test_a_pin_stops_the_thread() -> None:
    ram = quiet(NINE_PATCH)
    place_needle(ram, (15, 48))
    press(ram, "A+UP", PIN_FRAMES)
    assert ram[STITCHING] and needle_point(ram) == (15, 37)


def test_a_moth_inside_the_sewn_piece_is_sewn_in() -> None:
    ram = quiet(0)
    place_flier(ram, 0, Flier(MOTH, 14, 178, 2, 1))
    after = stitched(ram, CORNER, CORNER_LEGS)
    assert after is not None
    assert word(after, CATCHES) == 1 and not live_fliers(after)


def test_the_moth_queen_tears_a_stitch_meant_to_trap_her() -> None:
    ram = quiet(LONE_STAR)
    place_flier(ram, 0, Flier(QUEEN, 14, 178, 2, 1))
    sewn = word(ram, SEWN)
    after = stitched(ram, CORNER, CORNER_LEGS)
    assert after is not None
    assert word(after, SEWN) == sewn and [after[base + FLIER_KIND] for base in live_fliers(after)] == [QUEEN]


def test_losing_the_last_thimble_unravels_the_quilt() -> None:
    ram = quiet(0)
    stitched_ram = stitched(ram, CORNER, CORNER_LEGS)
    assert stitched_ram is not None
    ram = stitched_ram
    place_needle(ram, START_POINT)
    ram[LIVES] = 1
    press(ram, "A+UP", 24)
    for _ in range(STILL_LIMIT):
        if ram[MODE] == UNRAVEL:
            break
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == UNRAVEL
    while ram[MODE] == UNRAVEL:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == INTRO and ram[LIVES] == FIRST_LIVES and word(ram, SEWN) == 0


def test_the_full_route_sews_every_quilt_in_order_in_about_five_minutes() -> None:
    frames = full_run()
    levels = [cartridge.level(ram) for ram in frames]
    assert levels == sorted(levels) and levels[-1] == LAST_QUILT
    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert frames[-1][MODE] == FINALE and not any(ram[MODE] in (LOST, UNRAVEL) for ram in frames)
    assert SHORTEST_RUN <= len(frames) <= LONGEST_RUN
    assert all(triple(frames[-1], QUILT_SPLITS + index * SPLIT_SIZE) for index in range(len(CAMPAIGN)))
    assert triple(frames[-1], TIMER) <= len(frames)


def test_every_cleared_quilt_hands_out_a_thimble() -> None:
    frames = full_run()
    clears = [(before, after) for before, after in zip(frames, frames[1:]) if after[MODE] == INTRO != before[MODE]]
    for before, after in clears:
        if before[MODE] == CLEAR:
            assert after[LIVES] == min(MOST_LIVES, before[LIVES] + 1)
    assert sum(before[MODE] == CLEAR for before, _ in clears) == LAST_QUILT


def test_the_finale_reaches_the_win_screen_and_waits_for_start() -> None:
    ram = bytearray(full_run()[-1])
    while ram[MODE] == FINALE:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == WIN
    press(ram, "START", 1)
    assert ram[MODE] == WIN
    press(ram, "", LONG_HOLD)
    press(ram, "START", 1)
    assert ram[MODE] == 0


def test_every_campaign_quilt_starts_fair() -> None:
    for level, quilt in enumerate(CAMPAIGN):
        ram = playing(level)
        assert on_seam(ram, needle_point(ram)) and word(ram, SEWN) * PERCENT < quilt.goal * CELLS
        assert len(live_fliers(ram)) == len(quilt.fliers)
        assert ram[LIVES] == FIRST_LIVES and ram[MODE] == PLAY
