from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import Gait, Ledge, move_body, place, set_velocity, spot, velocity, wrapped
from retrospeedlab.games.goose_joust.brains import think
from retrospeedlab.games.goose_joust.breeds import BREEDS
from retrospeedlab.games.goose_joust.codes import DIVING, FLYING, GONE, HATCHING, SPAWN, SPLASH, SWIM, SWIMMING
from retrospeedlab.games.goose_joust.layout import (
    BODY_X,
    BODY_Y,
    HERO,
    RIVAL_AIM,
    RIVAL_HEADING,
    RIVAL_KIND,
    RIVAL_STATE,
    RIVAL_TIMER,
    SPAWN_TIMER,
    SPAWNED,
)
from retrospeedlab.games.goose_joust.riders import RIVAL_BASES, present
from retrospeedlab.games.goose_joust.tuning import SPAWN_FRAMES, SUB, WIDE
from retrospeedlab.games.shared.ram import set_word, word

FLAP_PUSH = 3
DIVE_PULL, DIVE_FALL = 2, 44
SPLASH_BOUNCE = -26
SWIM_SPEED = 5
HATCH_CLIMB = 30
EMPTY_WAIT = 20
GAITS = {kind: Gait(breed.top_speed, breed.lift, FLAP_PUSH, breed.top_speed // 2) for kind, breed in BREEDS.items()}


def free_slot(ram: bytearray) -> int | None:
    return next((base for base in RIVAL_BASES if ram[base + RIVAL_STATE] == GONE), None)


def hatch_rival(ram: bytearray, base: int, kind: int, x: int, y: int) -> None:
    place(ram, base, x, y)
    ram[base + RIVAL_KIND], ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = kind, HATCHING, SPAWN_FRAMES
    ram[base + RIVAL_AIM] = max(0, y - HATCH_CLIMB)


def farthest_spawn(ram: bytearray, arena: Arena) -> tuple[int, int]:
    hx, hy = spot(ram, HERO)
    return max(arena.spawns, key=lambda point: abs(wrapped(point[0] - hx)) + abs(point[1] - hy))


def spawn_rivals(ram: bytearray, arena: Arena) -> int:
    ram[SPAWN_TIMER] = max(0, ram[SPAWN_TIMER] - 1)
    crowd = present(ram)
    if ram[SPAWNED] >= arena.roster or len(crowd) >= arena.crowd:
        return 0
    if not crowd:
        ram[SPAWN_TIMER] = min(ram[SPAWN_TIMER], EMPTY_WAIT)
    base = free_slot(ram)
    if ram[SPAWN_TIMER] or base is None:
        return 0
    kind = arena.breeds[ram[SPAWNED] % len(arena.breeds)]
    hatch_rival(ram, base, kind, *farthest_spawn(ram, arena))
    ram[SPAWNED] += 1
    ram[SPAWN_TIMER] = arena.spawn_gap
    return SPAWN


def wake(ram: bytearray, base: int) -> None:
    ram[base + RIVAL_TIMER] = max(0, ram[base + RIVAL_TIMER] - 1)
    if not ram[base + RIVAL_TIMER]:
        ram[base + RIVAL_STATE] = FLYING
        ram[base + RIVAL_HEADING] = int(wrapped(spot(ram, HERO)[0] - spot(ram, base)[0]) < 0)


def paddle(ram: bytearray, base: int, push: int, water: int) -> None:
    set_word(ram, base + BODY_X, (word(ram, base + BODY_X) + push * SWIM_SPEED) % WIDE)
    set_word(ram, base + BODY_Y, water * SUB)
    set_velocity(ram, base, 0, 0)


def surface(ram: bytearray, base: int, water: int) -> int:
    if spot(ram, base)[1] <= water:
        return 0
    set_word(ram, base + BODY_Y, water * SUB)
    if BREEDS[ram[base + RIVAL_KIND]].habit == SWIM:
        ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = SWIMMING, 0
        set_velocity(ram, base, 0, 0)
        return SPLASH
    set_velocity(ram, base, velocity(ram, base)[0], SPLASH_BOUNCE)
    return SPLASH


def fly_rival(ram: bytearray, base: int, ledges: tuple[Ledge, ...], water: int | None, frame: int) -> int:
    kind = ram[base + RIVAL_KIND]
    push, flap = think(ram, base, BREEDS[kind], water, frame)
    if ram[base + RIVAL_STATE] == SWIMMING and water is not None:
        paddle(ram, base, push, water)
        return 0
    if ram[base + RIVAL_STATE] == DIVING:
        vx, vy = velocity(ram, base)
        set_velocity(ram, base, vx, min(DIVE_FALL, vy + DIVE_PULL))
    move_body(ram, base, push, flap, GAITS[kind], ledges, frame)
    return 0 if water is None else surface(ram, base, water)


def update_rivals(ram: bytearray, ledges: tuple[Ledge, ...], water: int | None, frame: int) -> int:
    events = 0
    for base in present(ram):
        if ram[base + RIVAL_STATE] == HATCHING:
            wake(ram, base)
        else:
            events |= fly_rival(ram, base, ledges, water, frame)
    return events
