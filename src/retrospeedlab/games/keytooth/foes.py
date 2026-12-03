from retrospeedlab.games.keytooth.body import DIRECTIONS, Body, center, foe_solid, place, point_at, travel
from retrospeedlab.games.keytooth.codes import LOCKJAW, LOCKJAW_UP, MITE, PEEPER, SHACKLE
from retrospeedlab.games.keytooth.layout import (
    FOE_DIR,
    FOE_FLASH,
    FOE_HP,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_STATE,
    FOE_TIMER,
    FOE_X,
    FOE_Y,
    FOES,
)
from retrospeedlab.games.keytooth.pins import fire
from retrospeedlab.games.keytooth.plans import FloorPlan, Spot
from retrospeedlab.games.keytooth.tuning import FOE_HALF, TILE, WAKE_FRAMES
from retrospeedlab.games.shared.ram import Memory

ASLEEP, AWAKE, LEAPING = range(3)
HEALTH = {MITE: 1, SHACKLE: 2, PEEPER: 2, LOCKJAW: 3, LOCKJAW_UP: 3}
DROP_ODDS = {MITE: 2, SHACKLE: 3, PEEPER: 4, LOCKJAW: 4, LOCKJAW_UP: 4}
DROP_ROLL = 8
MITE_SPEED = 9
MITE_DIAGONAL = 7
REST_FRAMES = 44
LEAP_FRAMES = 18
LEAP_SPEED = 30
LEAP_DIAGONAL = 21
PEEP_EVERY = 110
PEEP_WARNING = 24
JAW_SPEED = 20
HALF_TILE = TILE // 2
FOES_END = FOES + FOE_SLOTS * FOE_SIZE
DIAGONAL_WEIGHT = 7
STRAIGHT_WEIGHT = 10


def foe_base(slot: int) -> int:
    return FOES + slot * FOE_SIZE


def foe_body(ram: Memory, plan: FloorPlan, slot: int) -> Body:
    base = foe_base(slot)
    return Body(base + FOE_X, base + FOE_Y, FOE_HALF, foe_solid(ram, plan))


def foe_point(ram: Memory, slot: int) -> tuple[int, int]:
    base = foe_base(slot)
    return point_at(ram, base + FOE_X, base + FOE_Y)


def living(ram: Memory) -> list[int]:
    return [slot for slot in range(FOE_SLOTS) if ram[foe_base(slot) + FOE_KIND]]


def awake(ram: Memory, slot: int) -> bool:
    return ram[foe_base(slot) + FOE_STATE] != ASLEEP


def spawn(ram: bytearray, plan: FloorPlan, spot: Spot) -> None:
    slot = next((slot for slot in range(FOE_SLOTS) if not ram[foe_base(slot) + FOE_KIND]), None)
    if slot is None:
        return
    base = foe_base(slot)
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    ram[base + FOE_KIND], ram[base + FOE_HP] = spot.kind, HEALTH[spot.kind]
    ram[base + FOE_TIMER] = WAKE_FRAMES
    place(ram, foe_body(ram, plan, slot), spot.column * TILE + HALF_TILE, spot.row * TILE + HALF_TILE)


def clear_foes(ram: bytearray) -> None:
    ram[FOES:FOES_END] = bytes(FOES_END - FOES)


def aim(dx: int, dy: int) -> int:
    scores = [(dx * ux + dy * uy) * (DIAGONAL_WEIGHT if ux and uy else STRAIGHT_WEIGHT) for ux, uy in DIRECTIONS]
    return scores.index(max(scores))


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def crawl(ram: bytearray, body: Body, hero: tuple[int, int]) -> None:
    x, y = center(ram, body)
    dx, dy = sign(hero[0] - x), sign(hero[1] - y)
    speed = MITE_DIAGONAL if dx and dy else MITE_SPEED
    if dx:
        travel(ram, body, True, dx * speed)
    if dy:
        travel(ram, body, False, dy * speed)


def leap(ram: bytearray, body: Body, base: int, hero: tuple[int, int]) -> None:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    if ram[base + FOE_STATE] == AWAKE:
        if not ram[base + FOE_TIMER]:
            x, y = center(ram, body)
            ram[base + FOE_STATE], ram[base + FOE_TIMER] = LEAPING, LEAP_FRAMES
            ram[base + FOE_DIR] = aim(hero[0] - x, hero[1] - y)
        return
    dx, dy = DIRECTIONS[ram[base + FOE_DIR]]
    speed = LEAP_DIAGONAL if dx and dy else LEAP_SPEED
    if dx:
        travel(ram, body, True, dx * speed)
    if dy:
        travel(ram, body, False, dy * speed)
    if not ram[base + FOE_TIMER]:
        ram[base + FOE_STATE], ram[base + FOE_TIMER] = AWAKE, REST_FRAMES


def peep(ram: bytearray, body: Body, base: int, hero: tuple[int, int]) -> None:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    if ram[base + FOE_TIMER]:
        return
    x, y = center(ram, body)
    fire(ram, x, y, aim(hero[0] - x, hero[1] - y))
    ram[base + FOE_TIMER] = PEEP_EVERY


def patrol(ram: bytearray, body: Body, base: int, upright: bool) -> None:
    step = 1 if ram[base + FOE_DIR] == 0 else -1
    if travel(ram, body, not upright, step * JAW_SPEED):
        ram[base + FOE_DIR] ^= 1


def wake(ram: bytearray, base: int) -> None:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    if not ram[base + FOE_TIMER]:
        ram[base + FOE_STATE] = AWAKE
        ram[base + FOE_TIMER] = PEEP_EVERY // 2 if ram[base + FOE_KIND] == PEEPER else REST_FRAMES // 2


def update_foe(ram: bytearray, plan: FloorPlan, slot: int, hero: tuple[int, int]) -> None:
    base = foe_base(slot)
    ram[base + FOE_FLASH] = max(0, ram[base + FOE_FLASH] - 1)
    if ram[base + FOE_STATE] == ASLEEP:
        wake(ram, base)
        return
    kind, body = ram[base + FOE_KIND], foe_body(ram, plan, slot)
    if kind == MITE:
        crawl(ram, body, hero)
    elif kind == SHACKLE:
        leap(ram, body, base, hero)
    elif kind == PEEPER:
        peep(ram, body, base, hero)
    elif kind in (LOCKJAW, LOCKJAW_UP):
        patrol(ram, body, base, kind == LOCKJAW_UP)


def update_foes(ram: bytearray, plan: FloorPlan, hero: tuple[int, int]) -> None:
    for slot in living(ram):
        update_foe(ram, plan, slot, hero)


def warning(ram: Memory, slot: int) -> bool:
    base = foe_base(slot)
    kind, state, timer = ram[base + FOE_KIND], ram[base + FOE_STATE], ram[base + FOE_TIMER]
    return kind == PEEPER and state == AWAKE and timer < PEEP_WARNING
