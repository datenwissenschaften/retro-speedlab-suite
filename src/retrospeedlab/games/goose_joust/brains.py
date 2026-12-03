from retrospeedlab.games.goose_joust.body import spot, velocity, wrapped
from retrospeedlab.games.goose_joust.breeds import Breed
from retrospeedlab.games.goose_joust.codes import DAZED, DIVE, DIVING, FLYING, HUNT, PATROL, SWIM, SWIMMING
from retrospeedlab.games.goose_joust.layout import (
    BODY_GROUND,
    HERO,
    RIVAL_AIM,
    RIVAL_HEADING,
    RIVAL_STATE,
    RIVAL_TIMER,
    RNG,
)
from retrospeedlab.games.shared.lcg import next_random

BANDS = (44, 72, 100, 128, 156)
PATROL_REST, PATROL_SPREAD = 80, 120
HUNT_REST, HUNT_ABOVE, HUNT_JITTER, HUNT_NEAR = 30, 12, 10, 10
AIM_TOP, AIM_BOTTOM = 30, 180
CRUISE, CRUISE_SPREAD = 34, 28
DIVE_NEAR, DIVE_DROP, DIVE_FRAMES, DIVE_REST = 16, 48, 34, 100
LEAP_NEAR, LEAP_LOW, LEAP_HIGH, LEAP_FRAMES = 20, 18, 100, 110
SINKING = 255
PANIC_DEPTH, PANIC_EVERY = 24, 5
TURN_CHANCE = 3


def heading(ram: bytearray, base: int) -> int:
    return -1 if ram[base + RIVAL_HEADING] else 1


def chase(ram: bytearray, base: int) -> int:
    dx = wrapped(spot(ram, HERO)[0] - spot(ram, base)[0])
    if abs(dx) <= HUNT_NEAR:
        return heading(ram, base)
    ram[base + RIVAL_HEADING] = int(dx < 0)
    return 1 if dx > 0 else -1


def patrol(ram: bytearray, base: int) -> int:
    if not ram[base + RIVAL_TIMER]:
        roll = next_random(ram, RNG)
        ram[base + RIVAL_TIMER] = PATROL_REST + roll % PATROL_SPREAD
        ram[base + RIVAL_AIM] = BANDS[roll % len(BANDS)]
        if roll % TURN_CHANCE == 0:
            ram[base + RIVAL_HEADING] ^= 1
    return heading(ram, base)


def hunt(ram: bytearray, base: int) -> int:
    if not ram[base + RIVAL_TIMER]:
        jitter = next_random(ram, RNG) % HUNT_JITTER
        ram[base + RIVAL_TIMER] = HUNT_REST
        ram[base + RIVAL_AIM] = max(AIM_TOP, min(AIM_BOTTOM, spot(ram, HERO)[1] - HUNT_ABOVE - jitter))
    return chase(ram, base)


def dive(ram: bytearray, base: int) -> int:
    x, y = spot(ram, base)
    hx, hy = spot(ram, HERO)
    if ram[base + RIVAL_STATE] == DIVING:
        if not ram[base + RIVAL_TIMER] or ram[base + BODY_GROUND]:
            ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = FLYING, DIVE_REST
        return 0
    if not ram[base + RIVAL_TIMER] and abs(wrapped(hx - x)) < DIVE_NEAR and hy - y > DIVE_DROP:
        ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = DIVING, DIVE_FRAMES
        return 0
    ram[base + RIVAL_AIM] = CRUISE + base % CRUISE_SPREAD
    return chase(ram, base)


def swim(ram: bytearray, base: int) -> int:
    x, y = spot(ram, base)
    hx, hy = spot(ram, HERO)
    if ram[base + RIVAL_STATE] == SWIMMING:
        if not ram[base + RIVAL_TIMER] and abs(wrapped(hx - x)) < LEAP_NEAR and LEAP_LOW < y - hy < LEAP_HIGH:
            ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = FLYING, LEAP_FRAMES
            ram[base + RIVAL_AIM] = max(AIM_TOP, hy - HUNT_ABOVE)
        return chase(ram, base)
    if not ram[base + RIVAL_TIMER]:
        ram[base + RIVAL_AIM] = SINKING
    return chase(ram, base)


def wants_flap(ram: bytearray, base: int, breed: Breed, water: int | None, frame: int) -> bool:
    y = spot(ram, base)[1]
    if ram[base + RIVAL_STATE] in (DAZED, DIVING, SWIMMING):
        return False
    if water is not None and y > water - PANIC_DEPTH and velocity(ram, base)[1] >= 0 and breed.habit != SWIM:
        return frame % PANIC_EVERY == 0
    return y > ram[base + RIVAL_AIM] and (frame + base) % breed.cadence == 0


def habit_push(ram: bytearray, base: int, breed: Breed, water: int | None) -> int:
    if breed.habit == PATROL:
        return patrol(ram, base)
    if breed.habit == DIVE:
        return dive(ram, base)
    if breed.habit == SWIM and water is not None:
        return swim(ram, base)
    if breed.habit == HUNT:
        return hunt(ram, base)
    return patrol(ram, base)


def think(ram: bytearray, base: int, breed: Breed, water: int | None, frame: int) -> tuple[int, bool]:
    ram[base + RIVAL_TIMER] = max(0, ram[base + RIVAL_TIMER] - 1)
    if ram[base + RIVAL_STATE] == DAZED:
        if not ram[base + RIVAL_TIMER]:
            ram[base + RIVAL_STATE] = FLYING
        return 0, False
    return habit_push(ram, base, breed, water), wants_flap(ram, base, breed, water, frame)
