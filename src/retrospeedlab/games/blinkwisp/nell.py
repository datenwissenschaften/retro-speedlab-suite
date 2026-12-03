from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import DIRECTIONS, nudge, travel
from retrospeedlab.games.blinkwisp.layout import (
    BLINK_GLOW,
    FACING,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    STRIDE,
    WISP_FLYING,
)
from retrospeedlab.games.blinkwisp.tuning import CORNER_ASSIST, DIAGONAL_WALK_SPEED, KNOCK_SPEED, SUBPIXELS, WALK_SPEED
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, B
from retrospeedlab.games.shared.ram import signed_byte


def stick(held: int) -> tuple[int, int]:
    return bool(held & RIGHT) - bool(held & LEFT), bool(held & DOWN) - bool(held & UP)


def walk(ram: bytearray, room: Room, dx: int, dy: int) -> None:
    speed = DIAGONAL_WALK_SPEED if dx and dy else WALK_SPEED
    blocked_x = bool(dx) and travel(ram, room, True, dx * speed)
    blocked_y = bool(dy) and travel(ram, room, False, dy * speed)
    if blocked_x and not dy:
        nudge(ram, room, True, dx, CORNER_ASSIST)
    if blocked_y and not dx:
        nudge(ram, room, False, dy, CORNER_ASSIST)
    ram[STRIDE] = (ram[STRIDE] + 1) & 0xFF


def knock(ram: bytearray, room: Room) -> None:
    ram[KNOCK_TIMER] -= 1
    travel(ram, room, True, signed_byte(ram, KNOCK_DX) * KNOCK_SPEED * SUBPIXELS)
    travel(ram, room, False, signed_byte(ram, KNOCK_DY) * KNOCK_SPEED * SUBPIXELS)


def steer(ram: bytearray, room: Room, held: int) -> None:
    dx, dy = stick(held)
    if not dx and not dy:
        ram[STRIDE] = 0
        return
    ram[FACING] = DIRECTIONS.index((dx, dy))
    planted = ram[BLINK_GLOW] or held & B and not ram[WISP_FLYING]
    if not planted:
        walk(ram, room, dx, dy)


def update_nell(ram: bytearray, room: Room, held: int) -> None:
    ram[INVULNERABLE] = max(0, ram[INVULNERABLE] - 1)
    ram[BLINK_GLOW] = max(0, ram[BLINK_GLOW] - 1)
    if ram[KNOCK_TIMER]:
        knock(ram, room)
        return
    steer(ram, room, held)
