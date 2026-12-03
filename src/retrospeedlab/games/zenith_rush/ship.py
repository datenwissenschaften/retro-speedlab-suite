from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, B
from retrospeedlab.games.zenith_rush.codes import SHOOT
from retrospeedlab.games.zenith_rush.effects import signal
from retrospeedlab.games.zenith_rush.layout import (
    CHAIN,
    COOLDOWN,
    FRAME,
    SAFETY,
    SHIP_X,
    SHIP_Y,
    SHOT_LIVE,
    SHOT_SIZE,
    SHOT_SLOTS,
    SHOT_X,
    SHOT_Y,
    SHOTS,
    TILT,
)
from retrospeedlab.games.zenith_rush.tuning import (
    CHAIN_SCROLL,
    CHAIN_SCROLL_CAP,
    FIRE_EVERY,
    SCROLL_BASE,
    SHIP_BOTTOM,
    SHIP_LEFT,
    SHIP_RIGHT,
    SHIP_SPEED,
    SHIP_START_X,
    SHIP_START_Y,
    SHIP_TOP,
    SHOT_SPREAD,
)

LEVEL_TILT, LEFT_TILT, RIGHT_TILT = 0, 1, 2
SHOT_LIFT = 8


def scroll_speed(ram: bytes | bytearray) -> int:
    return SCROLL_BASE + min(ram[CHAIN], CHAIN_SCROLL_CAP) * CHAIN_SCROLL


def place_ship(ram: bytearray) -> None:
    ram[SHIP_X], ram[SHIP_Y], ram[TILT], ram[COOLDOWN] = SHIP_START_X, SHIP_START_Y, LEVEL_TILT, 0


def axis(held: int, negative: int, positive: int) -> int:
    return bool(held & positive) - bool(held & negative)


def clamp_ship(ram: bytearray, x: int, y: int) -> None:
    ram[SHIP_X] = max(SHIP_LEFT, min(SHIP_RIGHT, x))
    ram[SHIP_Y] = max(SHIP_TOP, min(SHIP_BOTTOM, y))


def move_ship(ram: bytearray, held: int) -> None:
    dx, dy = axis(held, LEFT, RIGHT), axis(held, UP, DOWN)
    speed = SHIP_SPEED - (dx != 0 and dy != 0 and ram[FRAME] % 2 == 1)
    clamp_ship(ram, ram[SHIP_X] + dx * speed, ram[SHIP_Y] + dy * speed)
    ram[TILT] = LEFT_TILT if dx < 0 else RIGHT_TILT if dx > 0 else LEVEL_TILT


def launch_shot(ram: bytearray, x: int, y: int) -> None:
    for base in range(SHOTS, SHOTS + SHOT_SLOTS * SHOT_SIZE, SHOT_SIZE):
        if not ram[base + SHOT_LIVE]:
            ram[base + SHOT_LIVE], ram[base + SHOT_X], ram[base + SHOT_Y] = 1, x, y
            return


def fire(ram: bytearray, held: int) -> None:
    ram[COOLDOWN] = max(0, ram[COOLDOWN] - 1)
    if not held & B or ram[COOLDOWN]:
        return
    x, y = ram[SHIP_X], ram[SHIP_Y] - SHOT_LIFT
    launch_shot(ram, x - SHOT_SPREAD, y)
    launch_shot(ram, x + SHOT_SPREAD, y)
    ram[COOLDOWN] = FIRE_EVERY
    signal(ram, SHOOT)


def update_ship(ram: bytearray, held: int) -> None:
    ram[SAFETY] = max(0, ram[SAFETY] - 1)
    move_ship(ram, held)
    fire(ram, held)
