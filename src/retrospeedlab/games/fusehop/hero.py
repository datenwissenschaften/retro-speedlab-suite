from retrospeedlab.games.fusehop.codes import DOWN as FACING_DOWN
from retrospeedlab.games.fusehop.codes import (
    FLYOVER,
    HOP_BANNER,
    LAND,
    LANDING,
    LAUNCH,
    NO_WISH,
    OPPOSITE,
    PIT,
    SPIKES,
    STEPS,
)
from retrospeedlab.games.fusehop.effects import banner, signal
from retrospeedlab.games.fusehop.grid import kind, neighbor, spikes_up, tile_center, tile_of
from retrospeedlab.games.fusehop.jars import drop_jar, jar_at, kick_jar
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    DROP_BUFFER,
    FACING,
    HERO_X,
    HERO_Y,
    HOP_TARGET,
    HOPS,
    KICK_BUFFER,
    MOVING,
    STRIDE,
    WISH,
    WISH_BUFFER,
)
from retrospeedlab.games.fusehop.tuning import (
    ACTION_BUFFER_FRAMES,
    COUNT_LIMIT,
    HALF_TILE,
    HERO_SPEED,
    HOP_SPEED,
    HOP_TILES,
    TILE,
    WISH_BUFFER_FRAMES,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import Memory, set_word, word

DIRECTION_BITS = (UP, DOWN, LEFT, RIGHT)
STRIDE_MASK = 0xFF
HAZARDS = (PIT, SPIKES)


def place_hero(ram: bytearray, tile: int) -> None:
    ram[HERO_X], ram[HERO_Y] = tile_center(tile)
    ram[MOVING], ram[WISH], ram[FACING], ram[AIRBORNE] = 0, NO_WISH, FACING_DOWN, 0
    ram[WISH_BUFFER], ram[DROP_BUFFER], ram[KICK_BUFFER], ram[HOP_TARGET] = 0, 0, 0, 0


def hero_tile(ram: Memory) -> int:
    return tile_of(ram[HERO_X], ram[HERO_Y])


def centered(ram: Memory) -> bool:
    return ram[HERO_X] % TILE == HALF_TILE and ram[HERO_Y] % TILE == HALF_TILE


def walkable(ram: Memory, tile: int | None) -> bool:
    if tile is None:
        return False
    here = kind(ram, tile)
    if here not in LANDING and (here != SPIKES or spikes_up(ram)):
        return False
    return tile == hero_tile(ram) or jar_at(ram, tile) is None


def read_wish(ram: bytearray, held: int, pressed: int) -> None:
    ram[WISH_BUFFER] = max(0, ram[WISH_BUFFER] - 1)
    fresh = [direction for direction, bit in enumerate(DIRECTION_BITS) if pressed & bit]
    if fresh:
        ram[WISH], ram[WISH_BUFFER] = fresh[-1], WISH_BUFFER_FRAMES
        return
    holding = [direction for direction, bit in enumerate(DIRECTION_BITS) if held & bit]
    if holding and ram[WISH] not in holding:
        ram[WISH] = holding[0]


def wanted(ram: Memory, held: int) -> bool:
    return ram[WISH] < len(STEPS) and bool(held & DIRECTION_BITS[ram[WISH]] or ram[WISH_BUFFER])


def steer(ram: bytearray, held: int) -> None:
    if not wanted(ram, held):
        ram[MOVING] = 0
        return
    ram[FACING] = ram[WISH]
    ram[MOVING] = int(walkable(ram, neighbor(hero_tile(ram), ram[WISH])))


def reverse(ram: bytearray, held: int) -> None:
    facing = ram[FACING] % len(STEPS)
    if not ram[MOVING] or not wanted(ram, held) or ram[WISH] != OPPOSITE[facing]:
        return
    step_x, step_y = STEPS[facing]
    behind = tile_of(ram[HERO_X] - step_x * HALF_TILE, ram[HERO_Y] - step_y * HALF_TILE)
    if walkable(ram, behind):
        ram[FACING] = ram[WISH]


def act(ram: bytearray, pressed: int) -> None:
    if pressed & A:
        ram[DROP_BUFFER] = ACTION_BUFFER_FRAMES
    if pressed & B:
        ram[KICK_BUFFER] = ACTION_BUFFER_FRAMES
    tile = hero_tile(ram)
    if ram[DROP_BUFFER] and drop_jar(ram, tile):
        ram[DROP_BUFFER] = 0
    ahead = neighbor(tile, ram[FACING] % len(STEPS))
    if ram[KICK_BUFFER] and ahead is not None and kick_jar(ram, ahead, ram[FACING] % len(STEPS)):
        ram[KICK_BUFFER] = 0
    ram[DROP_BUFFER] = max(0, ram[DROP_BUFFER] - 1)
    ram[KICK_BUFFER] = max(0, ram[KICK_BUFFER] - 1)


def flight(ram: Memory, tile: int, direction: int) -> list[int]:
    passed: list[int] = []
    here = tile
    for _ in range(HOP_TILES):
        there = neighbor(here, direction)
        if there is None or kind(ram, there) not in FLYOVER or jar_at(ram, there) is not None:
            break
        passed.append(there)
        here = there
    return passed


def landing_tile(ram: Memory, tile: int, direction: int) -> int | None:
    landings = [there for there in flight(ram, tile, direction) if kind(ram, there) in LANDING]
    return landings[-1] if landings else None


def launch(ram: bytearray, direction: int) -> None:
    tile = hero_tile(ram)
    target = landing_tile(ram, tile, direction)
    if target is None:
        return
    passed = flight(ram, tile, direction)
    if any(kind(ram, there) in HAZARDS for there in passed[: passed.index(target)]):
        banner(ram, HOP_BANNER, 0)
    ram[HERO_X], ram[HERO_Y] = tile_center(tile)
    ram[MOVING], ram[FACING], ram[HOP_TARGET] = 0, direction, target
    ram[AIRBORNE] = max(abs(a - b) for a, b in zip(tile_center(tile), tile_center(target))) // HOP_SPEED
    set_word(ram, HOPS, min(COUNT_LIMIT, word(ram, HOPS) + 1))
    signal(ram, LAUNCH)


def fly(ram: bytearray) -> int | None:
    step_x, step_y = STEPS[ram[FACING] % len(STEPS)]
    ram[HERO_X] += step_x * HOP_SPEED
    ram[HERO_Y] += step_y * HOP_SPEED
    ram[AIRBORNE] -= 1
    if ram[AIRBORNE]:
        return None
    ram[HERO_X], ram[HERO_Y] = tile_center(ram[HOP_TARGET])
    signal(ram, LAND)
    return ram[HOP_TARGET]


def move_hero(ram: bytearray, held: int, pressed: int) -> int | None:
    read_wish(ram, held, pressed)
    if ram[AIRBORNE]:
        return fly(ram)
    act(ram, pressed)
    reverse(ram, held)
    if centered(ram):
        steer(ram, held)
    if not ram[MOVING]:
        return None
    step_x, step_y = STEPS[ram[FACING] % len(STEPS)]
    ram[HERO_X] += step_x * HERO_SPEED
    ram[HERO_Y] += step_y * HERO_SPEED
    ram[STRIDE] = (ram[STRIDE] + 1) & STRIDE_MASK
    return hero_tile(ram) if centered(ram) else None
