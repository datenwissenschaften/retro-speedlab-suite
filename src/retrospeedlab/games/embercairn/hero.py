from retrospeedlab.games.embercairn.codes import DASH, SMOKE, STRIDE
from retrospeedlab.games.embercairn.effects import spark
from retrospeedlab.games.embercairn.harm import hero_point
from retrospeedlab.games.embercairn.layout import (
    BUFFER_TIMER,
    BUFFERED,
    DASH_COOLDOWN,
    DASH_TIMER,
    DENY_TIMER,
    FACING,
    HERO_X,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    STRIDE_STEP,
    UPGRADES,
)
from retrospeedlab.games.embercairn.motion import DIRECTIONS, heading, scaled, shove
from retrospeedlab.games.embercairn.ring import light
from retrospeedlab.games.embercairn.tuning import (
    BUFFER_FRAMES,
    DASH_FRAMES,
    DASH_SPEED,
    DIAGONAL_WALK_SPEED,
    KNOCK_SPEED,
    STRIDE_BONUS,
    WALK_SPEED,
)
from retrospeedlab.games.embercairn.tuning import DASH_COOLDOWN as DASH_REST
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import Memory, signed_byte

TIMERS = (INVULNERABLE, DASH_COOLDOWN, DENY_TIMER)
BYTE = 0xFF


def stick(held: int) -> tuple[int, int]:
    return bool(held & RIGHT) - bool(held & LEFT), bool(held & DOWN) - bool(held & UP)


def walk_speed(ram: Memory, diagonal: bool) -> int:
    bonus = STRIDE_BONUS * ram[UPGRADES + STRIDE]
    return (DIAGONAL_WALK_SPEED if diagonal else WALK_SPEED) + (bonus * 7 // 10 if diagonal else bonus)


def remember(ram: bytearray, pressed: int) -> None:
    if pressed & (A | B):
        ram[BUFFERED], ram[BUFFER_TIMER] = ram[BUFFERED] | pressed & (A | B), BUFFER_FRAMES
        return
    ram[BUFFER_TIMER] = max(0, ram[BUFFER_TIMER] - 1)
    if not ram[BUFFER_TIMER]:
        ram[BUFFERED] = 0


def act(ram: bytearray) -> int:
    if ram[BUFFERED] & B and not ram[DASH_COOLDOWN]:
        ram[DASH_TIMER], ram[DASH_COOLDOWN] = DASH_FRAMES, DASH_REST
        ram[BUFFERED] &= ~B & BYTE
        x, y = hero_point(ram)
        spark(ram, x, y + 4, SMOKE, 0)
        return DASH
    if ram[BUFFERED] & A:
        ram[BUFFERED] &= ~A & BYTE
        return light(ram, hero_point(ram))
    return 0


def walk(ram: bytearray, dx: int, dy: int) -> None:
    if not dx and not dy:
        ram[STRIDE_STEP] = 0
        return
    speed = walk_speed(ram, bool(dx and dy))
    shove(ram, HERO_X, dx * speed, dy * speed)
    ram[STRIDE_STEP] = (ram[STRIDE_STEP] + 1) & BYTE


def update_hero(ram: bytearray, held: int, pressed: int) -> int:
    for address in TIMERS:
        ram[address] = max(0, ram[address] - 1)
    remember(ram, pressed)
    if ram[KNOCK_TIMER]:
        ram[KNOCK_TIMER] -= 1
        shove(ram, HERO_X, signed_byte(ram, KNOCK_DX) * KNOCK_SPEED, signed_byte(ram, KNOCK_DY) * KNOCK_SPEED)
        return 0
    dx, dy = stick(held)
    if dx or dy:
        ram[FACING] = heading(dx, dy)
    if ram[DASH_TIMER]:
        ram[DASH_TIMER] -= 1
        shove(ram, HERO_X, *scaled(*DIRECTIONS[ram[FACING]], DASH_SPEED))
        return 0
    event = act(ram)
    if event == DASH:
        return event
    walk(ram, dx, dy)
    return event
