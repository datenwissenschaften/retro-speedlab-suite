from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, signed_word
from retrospeedlab.games.zenith_rush.codes import FOE_FIRE, STRIKE, WARN
from retrospeedlab.games.zenith_rush.effects import signal
from retrospeedlab.games.zenith_rush.layout import (
    BULLET_KIND,
    BULLET_SIZE,
    BULLET_SLOTS,
    BULLET_VX,
    BULLET_VY,
    BULLET_X,
    BULLET_Y,
    BULLETS,
    LANE_SIZE,
    LANE_SLOTS,
    LANE_TIMER,
    LANE_X,
    LANES,
    SHIP_X,
    SHIP_Y,
)
from retrospeedlab.games.zenith_rush.trig import TURN, heading, velocity
from retrospeedlab.games.zenith_rush.tuning import LANE_STRIKE, LANE_WARN, SUB

MARGIN = 8 * SUB
RIGHT_EDGE = (256 + 8) * SUB
BOTTOM_EDGE = (240 + 8) * SUB
BULLET_BASES = range(BULLETS, BULLETS + BULLET_SLOTS * BULLET_SIZE, BULLET_SIZE)
LANE_BASES = range(LANES, LANES + LANE_SLOTS * LANE_SIZE, LANE_SIZE)


def bullet_x(ram: bytes | bytearray, base: int) -> int:
    return signed_word(ram, base + BULLET_X) // SUB


def bullet_y(ram: bytes | bytearray, base: int) -> int:
    return signed_word(ram, base + BULLET_Y) // SUB


def spawn_bullet(ram: bytearray, kind: int, x: int, y: int, angle: int, speed: int) -> None:
    for base in BULLET_BASES:
        if not ram[base + BULLET_KIND]:
            vx, vy = velocity(angle, speed)
            ram[base + BULLET_KIND] = kind
            set_word(ram, base + BULLET_X, x & 0xFFFF)
            set_word(ram, base + BULLET_Y, y & 0xFFFF)
            set_byte(ram, base + BULLET_VX, vx)
            set_byte(ram, base + BULLET_VY, vy)
            return


def aim_at_ship(ram: bytes | bytearray, x: int, y: int) -> int:
    return heading(ram[SHIP_X] * SUB - x, ram[SHIP_Y] * SUB - y)


def fan(ram: bytearray, kind: int, x: int, y: int, centre: int, count: int, spread: int, speed: int) -> None:
    first = centre - spread * (count - 1) // 2
    for index in range(count):
        spawn_bullet(ram, kind, x, y, first + index * spread, speed)
    signal(ram, FOE_FIRE)


def aimed_fan(ram: bytearray, kind: int, x: int, y: int, count: int, spread: int, speed: int) -> None:
    fan(ram, kind, x, y, aim_at_ship(ram, x, y), count, spread, speed)


def ring(ram: bytearray, kind: int, x: int, y: int, count: int, offset: int, speed: int) -> None:
    for index in range(count):
        spawn_bullet(ram, kind, x, y, offset + index * TURN // count, speed)
    signal(ram, FOE_FIRE)


def update_bullets(ram: bytearray) -> None:
    for base in BULLET_BASES:
        if not ram[base + BULLET_KIND]:
            continue
        x = signed_word(ram, base + BULLET_X) + signed_byte(ram, base + BULLET_VX)
        y = signed_word(ram, base + BULLET_Y) + signed_byte(ram, base + BULLET_VY)
        if not (-MARGIN < x < RIGHT_EDGE and -MARGIN < y < BOTTOM_EDGE):
            ram[base + BULLET_KIND] = 0
            continue
        set_word(ram, base + BULLET_X, x & 0xFFFF)
        set_word(ram, base + BULLET_Y, y & 0xFFFF)


def clear_bullets(ram: bytearray) -> None:
    for base in BULLET_BASES:
        ram[base + BULLET_KIND] = 0
    for base in LANE_BASES:
        ram[base + LANE_TIMER] = 0


def open_lane(ram: bytearray, x: int) -> None:
    for base in LANE_BASES:
        if not ram[base + LANE_TIMER]:
            ram[base + LANE_TIMER], ram[base + LANE_X] = LANE_WARN + LANE_STRIKE, max(0, min(255, x))
            signal(ram, WARN)
            return


def striking(timer: int) -> bool:
    return 0 < timer <= LANE_STRIKE


def update_lanes(ram: bytearray) -> None:
    for base in LANE_BASES:
        ram[base + LANE_TIMER] = max(0, ram[base + LANE_TIMER] - 1)
        if ram[base + LANE_TIMER] == LANE_STRIKE:
            signal(ram, STRIKE)
