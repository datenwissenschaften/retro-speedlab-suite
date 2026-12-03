from collections.abc import Iterator

from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.codes import AIM, BUST, ENDLESS_OVER, INTRO, SUNK, TITLE, WIN
from retrospeedlab.games.scarabogey.endless_holes import endless_hole
from retrospeedlab.games.scarabogey.flow import begin_garden
from retrospeedlab.games.scarabogey.layout import (
    BALL_X,
    BALL_Y,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    HEADING,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    STROKES,
    UNLOCKED,
)
from retrospeedlab.games.scarabogey.ramp import RAMP_CAP
from retrospeedlab.games.scarabogey.reach import UNREACHED, flow_distance, sinkable
from retrospeedlab.games.scarabogey.stage import hole_of
from retrospeedlab.games.scarabogey.tuning import BUST_OVER_PAR
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word, triple, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.scarabogey.helpers import FULL_RUN, full_run, powered_on, press, until
from tests.games.scarabogey.pilot import plan, shot_presses

SELECT_FRAME = 40
TITLE_FRAMES = 120
SEEDS = tuple(range(0x0123, 0xFFFF, 0x1001))
LEVELS = range(RAMP_CAP + 12)
DRIVEN = ((0x0123, 0), (0x4567, RAMP_CAP // 2), (0x89AB, RAMP_CAP + 3))
HOLE_LIMIT = 60 * 60 * 3
PLAY_FRAMES = 900
PATROL = ("A", "", "", "A", "", "", "", "", "LEFT", "LEFT")


def endless_started(idle_frames: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "", idle_frames)
    press(ram, "SELECT", 1)
    return ram


def endless_hole_ram(seed: int, number: int) -> bytearray:
    ram = powered_on(True)
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    begin_garden(ram)
    return until(ram, AIM)


def patrol() -> Iterator[tuple[bool, ...]]:
    for frame in range(PLAY_FRAMES):
        yield buttons_of(PATROL[frame // 6 % len(PATROL)])


def played(ram: bytearray) -> list[bytes]:
    frames: list[bytes] = []
    for buttons in patrol():
        cartridge.step(ram, buttons)
        frames.append(bytes(ram))
    return frames


def without_latch(ram: bytes | bytearray) -> bytes:
    return bytes(ram[:PREVIOUS_BUTTONS]) + bytes(ram[PREVIOUS_BUTTONS + 1 :])


def pilot_sinks(ram: bytearray) -> None:
    for _ in range(HOLE_LIMIT):
        if ram[MODE] in (SUNK, BUST):
            return
        if ram[MODE] != AIM:
            press(ram, "", 1)
            continue
        shot, flight = plan(hole_of(ram), triple(ram, BALL_X), triple(ram, BALL_Y), word(ram, HEADING))
        for names in shot_presses(word(ram, HEADING), shot, flight):
            press(ram, names, 1)


def test_select_on_a_locked_title_changes_nothing() -> None:
    pressed, idle = powered_on(False), powered_on(False)
    for frame in range(TITLE_FRAMES):
        press(pressed, "SELECT" if frame % 3 else "", 1)
        press(idle, "", 1)
        assert without_latch(pressed) == without_latch(idle)
    press(pressed, "", 1)
    press(idle, "", 1)
    assert pressed == idle and pressed[MODE] == TITLE and not cartridge.endless(bytes(pressed))


def test_an_unlocked_campaign_plays_the_same_frames_as_a_locked_one() -> None:
    ram = powered_on(True)
    locked_win = unlocked_win = None
    for frame, (buttons, locked) in enumerate(zip(route_frames(load_route(FULL_RUN)), full_run())):
        cartridge.step(ram, buttons)
        assert ram[UNLOCKED] == 1 and locked[UNLOCKED] == 0
        assert ram[:UNLOCKED] == locked[:UNLOCKED] and ram[UNLOCKED + 1 :] == locked[UNLOCKED + 1 :]
        locked_win = frame if locked_win is None and cartridge.won(locked) else locked_win
        unlocked_win = frame if unlocked_win is None and cartridge.won(bytes(ram)) else unlocked_win
    assert locked_win is not None and unlocked_win == locked_win


def test_winning_the_campaign_unlocks_endless_on_the_title() -> None:
    ram = bytearray(full_run()[-1])
    assert ram[MODE] == WIN and not ram[UNLOCKED]
    while ram[MODE_TIMER]:
        press(ram, "", 1)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED]
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram))


def test_select_on_an_unlocked_title_starts_endless() -> None:
    ram = endless_started(SELECT_FRAME)
    state = bytes(ram)
    assert cartridge.endless(state) and not cartridge.won(state) and cartridge.level(state) == 0
    assert hole_of(ram) is endless_hole(word(ram, ENDLESS_SEED), 0)
    campaign = powered_on(True)
    press(campaign, "START", 1)
    assert campaign[MODE] == INTRO and not cartridge.endless(bytes(campaign))


def test_endless_runs_are_deterministic_and_seeded_by_the_title() -> None:
    first, second = played(endless_started(SELECT_FRAME)), played(endless_started(SELECT_FRAME))
    assert first == second
    assert not any(cartridge.won(ram) for ram in first)
    seeds = word(endless_started(SELECT_FRAME), ENDLESS_SEED), word(endless_started(SELECT_FRAME + 1), ENDLESS_SEED)
    assert seeds[0] != seeds[1]
    assert any(endless_hole(seeds[0], n).tiles != endless_hole(seeds[1], n).tiles for n in range(RAMP_CAP))


def test_every_generated_hole_is_sinkable_and_has_a_flow_field() -> None:
    for seed in SEEDS:
        for number in LEVELS:
            hole = endless_hole(seed, number)
            assert sinkable(hole), (seed, number)
            assert flow_distance(hole, *hole.tee) != UNREACHED, (seed, number)
            assert 1 < hole.par <= 6 and len(hole.name) <= 16


def test_generated_holes_grow_harder_up_to_the_cap() -> None:
    early = [endless_hole(seed, 0) for seed in SEEDS]
    late = [endless_hole(seed, RAMP_CAP + 5) for seed in SEEDS]
    assert sum(hole.par for hole in late) > sum(hole.par for hole in early)
    assert sum(flow_distance(hole, *hole.tee) for hole in late) > sum(flow_distance(hole, *hole.tee) for hole in early)


def test_the_pilot_sinks_generated_holes_through_the_real_step() -> None:
    for seed, number in DRIVEN:
        ram = endless_hole_ram(seed, number)
        pilot_sinks(ram)
        assert ram[MODE] == SUNK, (seed, number)


def test_sinking_an_endless_hole_tees_up_the_next_one() -> None:
    ram = endless_hole_ram(0x0BAD, 0)
    seed, first = word(ram, ENDLESS_SEED), hole_of(ram)
    pilot_sinks(ram)
    assert ram[MODE] == SUNK and cartridge.level(bytes(ram)) == 0
    until(ram, AIM)
    assert cartridge.level(bytes(ram)) == 1 and cartridge.endless(bytes(ram)) and ram[STROKES] == 0
    assert hole_of(ram) is endless_hole(seed, 1) and hole_of(ram) is not first


def test_running_out_of_strokes_ends_endless_on_its_own_screen() -> None:
    ram = endless_hole_ram(0x0BAD, 3)
    ram[STROKES] = hole_of(ram).par + BUST_OVER_PAR - 1
    press(ram, "A", 1)
    press(ram, "", 2)
    press(ram, "A", 1)
    until(ram, BUST)
    until(ram, ENDLESS_OVER)
    state = bytes(ram)
    assert cartridge.endless(state) and cartridge.level(state) == 3 and not cartridge.won(state)
    press(ram, "START", 1)
    assert ram[MODE] == ENDLESS_OVER
    while ram[MODE_TIMER]:
        press(ram, "", 1)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] and not cartridge.endless(bytes(ram))
