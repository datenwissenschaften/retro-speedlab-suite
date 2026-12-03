import re
from math import dist

import pytest

from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.codes import COUNTDOWN, CROWNED, FIRE, INTRO, LOST, RACE, SAND, THUD, TITLE, WIN
from retrospeedlab.games.saltskid.courses import COURSES, LAST_COURSE
from retrospeedlab.games.saltskid.geometry import beside, track_of
from retrospeedlab.games.saltskid.layout import (
    BOOST,
    LAP,
    LEVEL,
    MODE,
    MODE_TIMER,
    OVERTAKES,
    PLACE,
    RETRIES,
    SAILS_FIRED,
    SOUND_EVENTS,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    WIND_POWER,
)
from retrospeedlab.games.saltskid.race import grid_skiff
from retrospeedlab.games.saltskid.rivals import grid_node, rival_views
from retrospeedlab.games.saltskid.skiff import load_skiff, store_skiff
from retrospeedlab.games.saltskid.terrain import field_of, kind_at
from retrospeedlab.games.saltskid.trig import HALF_TURN, TURN, wrapped
from retrospeedlab.games.saltskid.tuning import (
    BOOST_FRAMES,
    BOOST_TOP,
    CHARGE_LEVELS,
    NODE_UNITS,
    START_WINDOW,
    TOP_SPEED,
)
from retrospeedlab.games.shared.ram import triple, word
from tests.games.saltskid.helpers import NOTHING, cruising, full_run, powered_on, press, racing, until

SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")
GYPSUM, MIRAGE, DUNES = 2, 3, 4
CLEARANCE_NODES = 16
CLEARANCE_MARGIN = 8
IDLE_LIMIT = 60 * 60 * 3


def events_while(ram: bytearray, names: str, frames: int) -> int:
    seen = 0
    for _ in range(frames):
        press(ram, names, 1)
        seen |= word(ram, SOUND_EVENTS)
    return seen


def test_the_cartridge_follows_the_console_contract() -> None:
    assert cartridge.TITLE == "Saltskid"
    assert SEMANTIC_VERSION.fullmatch(cartridge.VERSION)
    assert cartridge.RAM_SIZE == 2048
    assert powered_on(False)[MODE] == TITLE


def test_start_puts_pell_last_on_the_grid() -> None:
    ram = powered_on(False)
    press(ram, "START", 1)
    assert ram[MODE] == INTRO
    until(ram, COUNTDOWN)
    progress = load_skiff(ram).progress
    assert ram[PLACE] == len(COURSES[0].rivals)
    assert all(view.dist > progress for view in rival_views(ram))
    until(ram, RACE)


def test_holding_a_sails_forward_along_the_track() -> None:
    ram = cruising(0, 4, 0, 0)
    start = load_skiff(ram).progress
    press(ram, "A", 90)
    skiff = load_skiff(ram)
    assert skiff.progress > start + 10 * NODE_UNITS
    assert skiff.speed > TOP_SPEED // 2


def test_a_drift_fills_the_sail_and_letting_go_fires_it() -> None:
    ram = cruising(0, 90, 0, TOP_SPEED)
    press(ram, "A+B+RIGHT", 24)
    skiff = load_skiff(ram)
    assert skiff.drifting and skiff.charge >= CHARGE_LEVELS[0] and abs(skiff.slip) > 0
    assert events_while(ram, "A", 1) & FIRE
    skiff = load_skiff(ram)
    assert skiff.boost and skiff.charge == 0 and word(ram, SAILS_FIRED) == 1
    press(ram, "A", 10)
    assert load_skiff(ram).speed > TOP_SPEED


def test_a_sail_start_needs_a_press_right_before_go() -> None:
    timed = powered_on(False)
    press(timed, "START", 1)
    until(timed, COUNTDOWN)
    while timed[MODE_TIMER] > START_WINDOW // 2:
        press(timed, "", 1)
    while timed[MODE] == COUNTDOWN:
        press(timed, "A", 1)
    assert timed[BOOST]

    early = powered_on(False)
    press(early, "START", 1)
    until(early, COUNTDOWN)
    while early[MODE] == COUNTDOWN:
        press(early, "A", 1)
    assert not early[BOOST]


def test_pillars_stop_the_skiff() -> None:
    course = COURSES[GYPSUM]
    rock = course.rocks[0]
    ram = cruising(GYPSUM, rock.at - 6, rock.side, TOP_SPEED)
    assert events_while(ram, "A", 30) & THUD
    rock_x, rock_y = beside(track_of(course), rock.at, rock.side)
    skiff = load_skiff(ram)
    assert dist((skiff.px, skiff.py), (rock_x, rock_y)) > rock.radius


def test_a_ramp_hops_the_skiff_over_the_dune() -> None:
    ramp, dune = COURSES[DUNES].bands[:2]
    ram = cruising(DUNES, ramp.start - 4, 0, TOP_SPEED)
    flown = 0
    for _ in range(60):
        press(ram, "A", 1)
        flown += bool(load_skiff(ram).air)
    assert flown > 20
    assert load_skiff(ram).node > dune.end
    assert load_skiff(ram).speed > TOP_SPEED * 3 // 4


def test_brine_lets_the_skiff_slide() -> None:
    brine = COURSES[MIRAGE].bands[0]
    slick = cruising(MIRAGE, brine.start + 2, (brine.left + brine.right) // 2, TOP_SPEED)
    salt = cruising(MIRAGE, brine.start - 20, 0, TOP_SPEED)
    press(slick, "A+RIGHT", 8)
    press(salt, "A+RIGHT", 8)
    assert abs(load_skiff(slick).slip) > abs(load_skiff(salt).slip)


@pytest.mark.parametrize("boost", (0, BOOST_FRAMES[-1]))
def test_sand_slows_the_skiff_even_under_a_fired_sail(boost: int) -> None:
    ram = cruising(0, 60, 60, BOOST_TOP)
    ram[BOOST] = boost
    field, skiff = field_of(COURSES[0]), load_skiff(ram)
    assert kind_at(field, skiff.px, skiff.py) == SAND
    press(ram, "A", 60)
    assert load_skiff(ram).speed < TOP_SPEED // 2


def test_driving_the_wrong_way_never_counts_a_lap() -> None:
    ram = racing(0)
    skiff = load_skiff(ram)
    skiff.heading = skiff.travel = (skiff.heading + HALF_TURN) % TURN
    store_skiff(ram, skiff)
    start = skiff.progress
    press(ram, "A", 600)
    assert load_skiff(ram).progress < start
    assert ram[LAP] == 0 and ram[MODE] == RACE


def test_idling_loses_the_race_and_runs_it_again() -> None:
    ram = racing(0)
    for _ in range(IDLE_LIMIT):
        if ram[MODE] == LOST:
            break
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == LOST and not cartridge.won(bytes(ram))
    while ram[MODE] == LOST:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == INTRO and ram[LEVEL] == 0 and ram[RETRIES] == 1
    until(ram, RACE)
    assert ram[PLACE] == len(COURSES[0].rivals)


def test_the_full_run_wins_every_race_in_order() -> None:
    run = full_run()
    levels = [cartridge.level(ram) for ram in run]
    assert levels == sorted(levels) and levels[-1] == LAST_COURSE
    first_win = next(index for index, ram in enumerate(run) if cartridge.won(ram))
    assert run[first_win][MODE] == CROWNED and run[-1][MODE] == WIN
    assert not any(ram[MODE] == LOST for ram in run)
    assert all(triple(run[-1], SPLITS + index * SPLIT_SIZE) for index in range(len(COURSES)))
    assert triple(run[-1], TIMER) == triple(run[first_win], TIMER)
    assert word(run[-1], OVERTAKES) > 0 and word(run[-1], SAILS_FIRED) > 0


def test_every_campaign_course_is_a_clean_loop() -> None:
    for course in COURSES:
        track = track_of(course)
        nodes = track.nodes
        reach = 2 * course.half_width + CLEARANCE_MARGIN
        for first in range(track.count):
            for second in range(first + CLEARANCE_NODES, track.count - CLEARANCE_NODES + first + 1):
                assert dist(nodes[first], nodes[second % track.count]) > reach, course.name
        field = field_of(course)
        for slot in range(len(course.rivals) + 1):
            x, y = beside(track, grid_node(slot), 0)
            assert kind_at(field, x, y) not in (SAND,), course.name
        skiff = grid_skiff(course, track)
        assert kind_at(field, skiff.px, skiff.py) != SAND


def test_the_wind_blows_on_windy_courses_only() -> None:
    windy, calm = racing(MIRAGE), racing(0)
    press(windy, "", 2)
    press(calm, "", 2)
    assert windy[WIND_POWER] and not calm[WIND_POWER]


def test_the_track_heading_turns_smoothly() -> None:
    for course in COURSES:
        track = track_of(course)
        steps = [abs(wrapped(track.headings[index] - track.headings[index - 1])) for index in range(track.count)]
        assert max(steps) < TURN // 10, course.name
