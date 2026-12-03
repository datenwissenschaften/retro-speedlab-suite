from dataclasses import dataclass

from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.geometry import FULL, Track, along, heading
from retrospeedlab.games.saltskid.layout import (
    RIVAL_ACTIVE,
    RIVAL_BOOST,
    RIVAL_DIST,
    RIVAL_DONE,
    RIVAL_HEADING,
    RIVAL_SIZE,
    RIVAL_SLIDE,
    RIVAL_SLOTS,
    RIVAL_SPEED,
    RIVAL_X,
    RIVAL_Y,
    RIVALS,
)
from retrospeedlab.games.saltskid.trig import SINE, STEP_SHIFT, STEPS, wrapped
from retrospeedlab.games.saltskid.tuning import NODE_UNITS, RIVAL_ACCEL, RIVAL_BRAKE, RIVAL_WOBBLE
from retrospeedlab.games.shared.ram import Memory, set_byte, set_triple, set_word, signed_byte, signed_triple, word

GRID_STEP = 3
SURGE_FRAMES = 50
SURGE_SHIFT = 2
SLIDE_FROM = 232
SLIDE_STEPS = 12
SLIDE_REACH = 2
WOBBLE_STRIDE = 3
WIND_TO_UNITS = 1


@dataclass(slots=True, frozen=True)
class RivalView:
    slot: int
    x: int
    y: int
    facing: int
    slide: int
    boost: int
    dist: int
    done: bool


def rival_base(slot: int) -> int:
    return RIVALS + slot * RIVAL_SIZE


def grid_node(slot: int) -> int:
    return -(GRID_STEP * slot + 1)


def place_rivals(ram: bytearray, course: Course, track: Track) -> None:
    ram[RIVALS : RIVALS + RIVAL_SLOTS * RIVAL_SIZE] = bytes(RIVAL_SLOTS * RIVAL_SIZE)
    for slot in range(len(course.rivals)):
        base = rival_base(slot)
        ram[base + RIVAL_ACTIVE] = 1
        set_triple(ram, base + RIVAL_DIST, grid_node(slot) * NODE_UNITS)
        locate(ram, course, track, slot)


def lane_of(course: Course, slot: int, dist: int) -> int:
    phase = (dist // NODE_UNITS * WOBBLE_STRIDE + slot * STEPS // RIVAL_SLOTS) % STEPS
    return course.rivals[slot].lane + SINE[phase] * RIVAL_WOBBLE // FULL


def locate(ram: bytearray, course: Course, track: Track, slot: int) -> None:
    base = rival_base(slot)
    dist = signed_triple(ram, base + RIVAL_DIST)
    x, y = along(track, dist, lane_of(course, slot, dist))
    set_word(ram, base + RIVAL_X, max(0, x))
    set_word(ram, base + RIVAL_Y, max(0, y))
    absolute = dist // NODE_UNITS
    ram[base + RIVAL_HEADING] = heading(track, absolute) >> STEP_SHIFT
    level = min(SLIDE_STEPS, (FULL - track.slow[absolute % track.count]) * SLIDE_STEPS // (FULL - SLIDE_FROM))
    turn = wrapped(heading(track, absolute + SLIDE_REACH) - heading(track, absolute - SLIDE_REACH))
    set_byte(ram, base + RIVAL_SLIDE, level if turn > 0 else -level)


def target_speed(ram: bytearray, course: Course, track: Track, slot: int, wind: int) -> int:
    base = rival_base(slot)
    absolute = signed_triple(ram, base + RIVAL_DIST) // NODE_UNITS
    slow = track.slow[absolute % track.count]
    rival = course.rivals[slot]
    if rival.surge and slow == FULL and track.slow[(absolute - 1) % track.count] < FULL:
        ram[base + RIVAL_BOOST] = SURGE_FRAMES
    pace = rival.pace * slow // FULL + wind * WIND_TO_UNITS
    return pace + (rival.pace >> SURGE_SHIFT if ram[base + RIVAL_BOOST] else 0)


def drive_rival(ram: bytearray, course: Course, track: Track, slot: int, wind: int, finish: int) -> None:
    base = rival_base(slot)
    target = target_speed(ram, course, track, slot, wind)
    speed = word(ram, base + RIVAL_SPEED)
    speed = min(target, speed + RIVAL_ACCEL) if speed < target else max(target, speed - RIVAL_BRAKE)
    set_word(ram, base + RIVAL_SPEED, speed)
    ram[base + RIVAL_BOOST] = max(0, ram[base + RIVAL_BOOST] - 1)
    dist = signed_triple(ram, base + RIVAL_DIST) + speed
    set_triple(ram, base + RIVAL_DIST, dist)
    if dist >= finish:
        ram[base + RIVAL_DONE] = 1
    locate(ram, course, track, slot)


def rival_view(ram: Memory, slot: int) -> RivalView:
    base = rival_base(slot)
    return RivalView(
        slot,
        word(ram, base + RIVAL_X),
        word(ram, base + RIVAL_Y),
        ram[base + RIVAL_HEADING],
        signed_byte(ram, base + RIVAL_SLIDE),
        ram[base + RIVAL_BOOST],
        signed_triple(ram, base + RIVAL_DIST),
        bool(ram[base + RIVAL_DONE]),
    )


def active_slots(ram: Memory) -> list[int]:
    return [slot for slot in range(RIVAL_SLOTS) if ram[rival_base(slot) + RIVAL_ACTIVE]]


def standings(ram: Memory) -> list[tuple[int, bool]]:
    return [
        (signed_triple(ram, rival_base(slot) + RIVAL_DIST), bool(ram[rival_base(slot) + RIVAL_DONE]))
        for slot in active_slots(ram)
    ]


def rival_views(ram: Memory) -> list[RivalView]:
    return [rival_view(ram, slot) for slot in active_slots(ram)]
