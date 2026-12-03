from collections.abc import Callable

from retrospeedlab.games.caromfist.body import FOE_BASES, arena, foe_spot, hero_spot, place_foe, sign
from retrospeedlab.games.caromfist.cargo import detour, pushed_out
from retrospeedlab.games.caromfist.carom import fly
from retrospeedlab.games.caromfist.codes import FLOORED, FLY, HURT, NONE, PLAY, RECOVER, SPAWN, WALK, WINDUP
from retrospeedlab.games.caromfist.crews import CREWS
from retrospeedlab.games.caromfist.crowd import think
from retrospeedlab.games.caromfist.harm import hurt_hero
from retrospeedlab.games.caromfist.layout import (
    FOE_COOL,
    FOE_FACING,
    FOE_FLASH,
    FOE_HITS,
    FOE_HOLD,
    FOE_KIND,
    FOE_STATE,
    FOE_TIMER,
    FOE_Y,
    FRAME,
    HERO_Z,
    INVULNERABLE,
    MODE,
)
from retrospeedlab.games.caromfist.tuning import BELT_BOTTOM, BELT_TOP

LINE_UP = 4
STRIKE_DEPTH = 6
STRIKE_HEIGHT = 8
TOO_CLOSE = 6
REACH_SLACK = 4
MOST_WINDING = 2
ROUSE_FLASH = 10


def foe_facing(ram: bytearray, base: int) -> int:
    return -1 if ram[base + FOE_FACING] else 1


def face_hero(ram: bytearray, base: int) -> None:
    turn = sign(hero_spot(ram)[0] - foe_spot(ram, base)[0])
    if turn:
        ram[base + FOE_FACING] = int(turn < 0)


def winding(ram: bytearray) -> int:
    return sum(1 for base in FOE_BASES if ram[base + FOE_KIND] != NONE and ram[base + FOE_STATE] == WINDUP)


def target_x(ram: bytearray, base: int) -> int:
    (hx, _), (x, _) = hero_spot(ram), foe_spot(ram, base)
    left, right = arena(ram)
    side = sign(x - hx) or 1
    target = hx + side * ram[base + FOE_HOLD]
    return target if left <= target <= right else hx - side * ram[base + FOE_HOLD]


def stride(ram: bytearray, base: int) -> None:
    crew = CREWS[ram[base + FOE_KIND]]
    (_, hy), (x, y) = hero_spot(ram), foe_spot(ram, base)
    gap = target_x(ram, base) - x
    moved = x + sign(gap) * min(crew.speed, abs(gap))
    around = detour(ram, (moved, y))
    if not around and ram[FRAME] % 2 and not detour(ram, (moved, y + sign(hy - y))):
        around = sign(hy - y)
    y = max(BELT_TOP, min(BELT_BOTTOM, y + around))
    ram[base + FOE_Y] = y
    place_foe(ram, base, pushed_out(ram, (moved, y)))


def ready_to_strike(ram: bytearray, base: int) -> bool:
    crew = CREWS[ram[base + FOE_KIND]]
    (hx, hy), (x, y) = hero_spot(ram), foe_spot(ram, base)
    near = TOO_CLOSE <= abs(hx - x) <= crew.reach and abs(hy - y) <= LINE_UP
    calm = not ram[base + FOE_COOL] and not ram[INVULNERABLE] and ram[MODE] == PLAY
    return near and calm and winding(ram) < MOST_WINDING


def walk(ram: bytearray, base: int) -> None:
    ram[base + FOE_COOL] = max(0, ram[base + FOE_COOL] - 1)
    if not ram[base + FOE_TIMER]:
        think(ram, base)
    face_hero(ram, base)
    stride(ram, base)
    if ready_to_strike(ram, base):
        ram[base + FOE_STATE], ram[base + FOE_TIMER] = WINDUP, CREWS[ram[base + FOE_KIND]].windup


def strike(ram: bytearray, base: int) -> None:
    crew = CREWS[ram[base + FOE_KIND]]
    (hx, hy), (x, y) = hero_spot(ram), foe_spot(ram, base)
    direction = foe_facing(ram, base)
    reach = (hx - x) * direction
    if 0 <= reach <= crew.reach + REACH_SLACK and abs(hy - y) <= STRIKE_DEPTH and ram[HERO_Z] <= STRIKE_HEIGHT:
        hurt_hero(ram, crew.damage, direction, 1)
    ram[base + FOE_STATE], ram[base + FOE_TIMER] = RECOVER, crew.recover


def windup(ram: bytearray, base: int) -> None:
    if not ram[base + FOE_TIMER]:
        strike(ram, base)


def recover(ram: bytearray, base: int) -> None:
    if not ram[base + FOE_TIMER]:
        ram[base + FOE_STATE], ram[base + FOE_COOL] = WALK, CREWS[ram[base + FOE_KIND]].cooldown
        think(ram, base)


def rise(ram: bytearray, base: int) -> None:
    if not ram[base + FOE_TIMER]:
        ram[base + FOE_STATE], ram[base + FOE_HITS] = WALK, 0
        ram[base + FOE_FLASH] = ROUSE_FLASH
        think(ram, base)


def steady(ram: bytearray, base: int) -> None:
    if not ram[base + FOE_TIMER]:
        ram[base + FOE_STATE] = WALK


BEHAVIOURS: dict[int, Callable[[bytearray, int], None]] = {
    SPAWN: rise,
    WALK: walk,
    WINDUP: windup,
    RECOVER: recover,
    HURT: steady,
    FLY: fly,
    FLOORED: rise,
}


def update_foes(ram: bytearray) -> None:
    for base in FOE_BASES:
        if ram[base + FOE_KIND] == NONE:
            continue
        ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
        ram[base + FOE_FLASH] = max(0, ram[base + FOE_FLASH] - 1)
        BEHAVIOURS[ram[base + FOE_STATE]](ram, base)
        if ram[MODE] != PLAY:
            return
