from collections.abc import Iterator

import numpy as np

from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.circuit import HEIGHT, WIDTH, endless_course
from retrospeedlab.games.saltskid.codes import ENDLESS_OVER, FINISH, INTRO, LOST, RACE, ROCK, TITLE, WIN
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.geometry import beside, track_of
from retrospeedlab.games.saltskid.layout import ENDLESS_SEED, MODE, MODE_TIMER, PREVIOUS_BUTTONS, UNLOCKED
from retrospeedlab.games.saltskid.ramp import ENDLESS_LAPS, RAMP_CAP
from retrospeedlab.games.saltskid.stage import course_of
from retrospeedlab.games.saltskid.terrain import field_of, kind_at
from retrospeedlab.games.saltskid.tuning import PROBE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.saltskid.helpers import FULL_RUN, NOTHING, endless_race, full_run, powered_on, press, until
from tests.games.saltskid.pilot import driver

SELECT_FRAME = 40
TITLE_FRAMES = 120
SEEDS = tuple(range(0x0123, 0xFFFF, 0x2001))
LEVELS = range(RAMP_CAP + 10)
DRIVEN = ((0x0123, 0), (0x4567, RAMP_CAP // 2), (0x89AB, RAMP_CAP + 3))
CLEARANCE_NODES = 16
CLEARANCE_MARGIN = 8
SIDE_STEP = 4
RACE_LIMIT = 60 * 60 * 2
PLAY_FRAMES = 900
PATROL = ("A", "A+RIGHT", "A+B+RIGHT", "A", "A+LEFT", "A+B+LEFT")


def endless_started(idle_frames: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "", idle_frames)
    press(ram, "SELECT", 1)
    return ram


def patrol() -> Iterator[tuple[bool, ...]]:
    for frame in range(PLAY_FRAMES):
        yield buttons_of(PATROL[frame // 20 % len(PATROL)])


def played(ram: bytearray) -> list[bytes]:
    frames: list[bytes] = []
    for buttons in patrol():
        cartridge.step(ram, buttons)
        frames.append(bytes(ram))
    return frames


def without_latch(ram: bytes | bytearray) -> bytes:
    return bytes(ram[:PREVIOUS_BUTTONS]) + bytes(ram[PREVIOUS_BUTTONS + 1 :])


def passable(course: Course, absolute: int) -> bool:
    track, field = track_of(course), field_of(course)
    reach = course.half_width - PROBE
    for side in range(-reach, reach + 1, SIDE_STEP):
        x, y = beside(track, absolute, side)
        probes = ((x - PROBE, y - PROBE), (x + PROBE, y - PROBE), (x - PROBE, y + PROBE), (x + PROBE, y + PROBE))
        if all(kind_at(field, px, py) != ROCK for px, py in probes):
            return True
    return False


def clean_loop(course: Course) -> bool:
    track = track_of(course)
    nodes = np.asarray(track.nodes, dtype=np.int64)
    margin = course.half_width + PROBE
    inside = bool(np.all((nodes >= margin) & (nodes <= np.array([WIDTH, HEIGHT]) - margin)))
    gaps = np.abs(np.arange(track.count)[:, None] - np.arange(track.count)[None, :])
    far = np.minimum(gaps, track.count - gaps) >= CLEARANCE_NODES
    squared = ((nodes[:, None, :] - nodes[None, :, :]) ** 2).sum(axis=2)
    apart = bool(np.all(squared[far] > (2 * course.half_width + CLEARANCE_MARGIN) ** 2))
    return inside and apart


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
    assert course_of(ram) is endless_course(word(ram, ENDLESS_SEED), 0)
    assert course_of(ram).laps == ENDLESS_LAPS

    campaign = powered_on(True)
    press(campaign, "START", 1)
    assert campaign[MODE] == INTRO and not cartridge.endless(bytes(campaign))


def test_endless_runs_are_deterministic_and_seeded_by_the_title() -> None:
    first, second = played(endless_started(SELECT_FRAME)), played(endless_started(SELECT_FRAME))
    assert first == second
    assert not any(cartridge.won(ram) for ram in first)
    seeds = word(endless_started(SELECT_FRAME), ENDLESS_SEED), word(endless_started(SELECT_FRAME + 1), ENDLESS_SEED)
    assert seeds[0] != seeds[1]
    for number in range(RAMP_CAP):
        assert endless_course(seeds[0], number).points != endless_course(seeds[1], number).points


def test_every_generated_circuit_is_a_clean_passable_loop() -> None:
    for seed in SEEDS:
        for number in LEVELS:
            course = endless_course(seed, number)
            assert clean_loop(course), course.name
            assert all(passable(course, absolute) for absolute in range(track_of(course).count)), course.name


def test_the_pilot_wins_generated_races_through_the_real_step() -> None:
    for seed, number in DRIVEN:
        ram = endless_race(seed, number)
        for _ in range(RACE_LIMIT):
            if ram[MODE] in (FINISH, LOST):
                break
            cartridge.step(ram, buttons_of(driver(ram)))
        assert ram[MODE] == FINISH, (seed, number)


def test_winning_an_endless_race_starts_the_next_one() -> None:
    ram = endless_race(0x0BAD, 0)
    seed, course = word(ram, ENDLESS_SEED), course_of(ram)
    for _ in range(RACE_LIMIT):
        if ram[MODE] == FINISH:
            break
        cartridge.step(ram, buttons_of(driver(ram)))
    assert cartridge.level(bytes(ram)) == 0
    while ram[MODE] == FINISH:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == INTRO and cartridge.level(bytes(ram)) == 1 and cartridge.endless(bytes(ram))
    assert course_of(ram) is endless_course(seed, 1) and course_of(ram) is not course
    until(ram, RACE)


def test_a_lost_race_ends_endless_on_its_own_screen() -> None:
    ram = endless_race(0x0BAD, 3)
    until(ram, RACE)
    while ram[MODE] == RACE:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == LOST
    while ram[MODE] == LOST:
        cartridge.step(ram, NOTHING)
    state = bytes(ram)
    assert ram[MODE] == ENDLESS_OVER and cartridge.endless(state) and cartridge.level(state) == 3
    assert not cartridge.won(state)
    press(ram, "START", 1)
    assert ram[MODE] == ENDLESS_OVER
    while ram[MODE_TIMER]:
        press(ram, "", 1)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] and not cartridge.endless(bytes(ram))
