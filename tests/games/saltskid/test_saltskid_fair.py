from math import dist

import pytest

from retrospeedlab.arcade.route_finder import BeamSearch, Candidate
from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.codes import RACE, SAND, THUD
from retrospeedlab.games.saltskid.courses import COURSES
from retrospeedlab.games.saltskid.geometry import Track, beside, node
from retrospeedlab.games.saltskid.layout import AIR, AIR_TOTAL, BOOST, LAP, RIVAL_DIST, SOUND_EVENTS
from retrospeedlab.games.saltskid.motion import open_at
from retrospeedlab.games.saltskid.ramp import RAMP_CAP
from retrospeedlab.games.saltskid.rivals import rival_base
from retrospeedlab.games.saltskid.skiff import load_skiff, store_skiff
from retrospeedlab.games.saltskid.stage import course_of, field_now, track_now
from retrospeedlab.games.saltskid.terrain import kind_at
from retrospeedlab.games.saltskid.trig import angle_of
from retrospeedlab.games.saltskid.tuning import (
    AIR_LIMIT,
    BOOST_FRAMES,
    BOOST_KICK,
    BOOST_TOP,
    NODE_SPACING,
    NODE_UNITS,
    SUBPIXELS,
    TOP_SPEED,
)
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_triple, word
from retrospeedlab.games.speedrun.saltskid import ACTION_TABLE, SaltskidRam
from tests.games.saltskid.helpers import CENTRE, cruising, endless_race, press, racing, until

GYPSUM = 2
CUT_NODES = 28
CUT_FRAMES = 400
ENDLESS_RACES = ((0x0123, 0), (0x89AB, RAMP_CAP + 3))
FASTEST = BOOST_TOP + BOOST_KICK[-1]
RAM_FRAMES = 40
SHOVED_SIDE = 6
VELL = 1
WIGGLE_FRAMES = 900
BEAM, SEARCH_STEPS = 10, 60
SAND_SHARE = 10


def widest_cut(track: Track) -> int:
    def saved(start: int) -> float:
        return CUT_NODES * NODE_UNITS - dist(node(track, start), node(track, start + CUT_NODES)) * NODE_UNITS

    return max(range(track.count), key=saved)


def race_ram(index: int) -> bytearray:
    if index < len(COURSES):
        return racing(index)
    return until(endless_race(*ENDLESS_RACES[index - len(COURSES)]), RACE)


@pytest.mark.parametrize("index", range(len(COURSES) + len(ENDLESS_RACES)))
def test_a_cut_across_the_infield_under_sail_is_slower_than_the_track(index: int) -> None:
    ram = race_ram(index)
    track, course = track_now(ram), course_of(ram)
    start = widest_cut(track)
    target = node(track, start + CUT_NODES)
    skiff = load_skiff(ram)
    x, y = node(track, start)
    skiff.x, skiff.y = x * SUBPIXELS + CENTRE, y * SUBPIXELS + CENTRE
    skiff.heading = skiff.travel = angle_of(target[0] - x, target[1] - y)
    skiff.speed, skiff.boost, skiff.node, skiff.progress = BOOST_TOP, BOOST_FRAMES[-1], start, start * NODE_UNITS
    store_skiff(ram, skiff)
    frames = 0
    while frames < CUT_FRAMES and dist((skiff.px, skiff.py), target) >= course.half_width:
        press(ram, "A", 1)
        frames += 1
        skiff = load_skiff(ram)
    gained = skiff.progress - start * NODE_UNITS
    assert gained * NODE_SPACING * SUBPIXELS < TOP_SPEED * NODE_UNITS * frames


@pytest.mark.parametrize("air", (0, AIR_LIMIT))
def test_no_pillar_can_be_rammed_or_flown_through(air: int) -> None:
    rock = COURSES[GYPSUM].rocks[0]
    ram = cruising(GYPSUM, rock.at - 6, rock.side, FASTEST)
    ram[BOOST], ram[AIR], ram[AIR_TOTAL] = BOOST_FRAMES[-1], air, air
    centre = beside(track_now(ram), rock.at, rock.side)
    heard = 0
    for _ in range(RAM_FRAMES):
        press(ram, "A", 1)
        heard |= word(ram, SOUND_EVENTS)
        skiff = load_skiff(ram)
        assert dist((skiff.px, skiff.py), centre) > rock.radius
    assert heard & THUD


def test_a_rival_never_shoves_the_skiff_into_a_pillar() -> None:
    rock = COURSES[GYPSUM].rocks[0]
    ram = cruising(GYPSUM, rock.at, SHOVED_SIDE, 0)
    set_triple(ram, rival_base(VELL) + RIVAL_DIST, rock.at * NODE_UNITS)
    for _ in range(RAM_FRAMES):
        press(ram, "", 1)
        skiff = load_skiff(ram)
        assert open_at(field_now(ram), skiff.x, skiff.y)


def test_circling_over_the_line_never_counts_a_lap() -> None:
    ram = cruising(0, -2, 0, TOP_SPEED)
    sides: set[bool] = set()
    for _ in range(WIGGLE_FRAMES):
        press(ram, "A+LEFT", 1)
        sides.add(load_skiff(ram).progress >= 0)
    assert sides == {False, True}
    assert ram[LAP] == 0 and load_skiff(ram).progress < track_now(ram).lap_units()


def test_a_beam_search_on_the_first_course_follows_the_track() -> None:
    start = racing(0)
    search = BeamSearch(cartridge, SaltskidRam, ACTION_TABLE, BEAM, SEARCH_STEPS, 0)
    frontier = [Candidate(start, [], 0, False)]
    for _ in range(SEARCH_STEPS):
        found = search.expand(frontier, 0)
        assert isinstance(found, dict)
        frontier = sorted(found.values(), key=lambda candidate: candidate.score, reverse=True)[:BEAM]
    ram, sand = bytearray(start), 0
    for presses in frontier[0].presses:
        cartridge.step(ram, buttons_of(presses))
        skiff = load_skiff(ram)
        sand += kind_at(field_now(ram), skiff.px, skiff.py) == SAND
    assert sand * SAND_SHARE < len(frontier[0].presses)
    assert load_skiff(ram).progress > load_skiff(start).progress
