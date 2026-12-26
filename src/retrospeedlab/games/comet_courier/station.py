import pyxel

from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BLUE,
    BROWN,
    DUSK,
    GOLD,
    RED,
    SKIN,
    SLATE,
    STEEL,
    WHITE,
)

PLATFORM_Y, PLATFORM_BOTTOM = 150, 200
CAR_TOP, CAR_HEIGHT, CAR_WIDTH, CAR_PITCH = 104, 40, 84, 90
WHEEL_Y = 148
LOCO_WIDTH = 84
WINDOWS = (10, 36, 62)
LAMP_X, LAMP_TOP = 34, 92
PUFFS = 6
PUFF_TRIP = 120


def wheel(x: int, radius: int, turn: int) -> None:
    pyxel.circ(x, WHEEL_Y, radius, BLACK)
    pyxel.circb(x, WHEEL_Y, radius, SLATE)
    for spoke in range(0, 180, 60):
        dx, dy = pyxel.cos(turn + spoke) * (radius - 1), pyxel.sin(turn + spoke) * (radius - 1)
        pyxel.line(x - dx, WHEEL_Y - dy, x + dx, WHEEL_Y + dy, SLATE)


def boy(x: int, clock: int) -> None:
    pyxel.circ(x + 7, CAR_TOP + 16, 3, SKIN)
    pyxel.rect(x + 4, CAR_TOP + 12, 7, 2, BROWN)
    pyxel.rect(x + 3, CAR_TOP + 20, 9, 4, RED)
    wave = round(pyxel.sin(clock * 14) * 3)
    pyxel.line(x + 2, CAR_TOP + 21, x - 3 + wave, CAR_TOP + 12, RED)
    pyxel.rect(x - 4 + wave, CAR_TOP + 9, 3, 3, SKIN)


def carriage(x: int, waving: bool, clock: int) -> None:
    pyxel.rect(x, CAR_TOP, CAR_WIDTH, CAR_HEIGHT, BLUE)
    pyxel.rect(x - 2, CAR_TOP - 6, CAR_WIDTH + 4, 7, SLATE)
    pyxel.line(x, CAR_TOP + 28, x + CAR_WIDTH - 1, CAR_TOP + 28, GOLD)
    pyxel.rect(x, CAR_TOP + CAR_HEIGHT - 4, CAR_WIDTH, 4, BLACK)
    for offset in WINDOWS:
        pyxel.rect(x + offset - 1, CAR_TOP + 5, 16, 16, BLACK)
        pyxel.rect(x + offset, CAR_TOP + 6, 14, 14, GOLD)
    if waving:
        pyxel.rect(x + WINDOWS[0], CAR_TOP + 6, 14, 14, BROWN)
        boy(x + WINDOWS[0], clock)
    for wheel_x in (x + 14, x + CAR_WIDTH - 14):
        wheel(wheel_x, 5, clock * 6)


def loco(x: int, clock: int) -> None:
    pyxel.rect(x, CAR_TOP - 8, 26, CAR_HEIGHT + 8, RED)
    pyxel.rect(x + 5, CAR_TOP - 2, 14, 12, GOLD)
    pyxel.rect(x - 2, CAR_TOP - 12, 30, 5, BLACK)
    pyxel.rect(x + 26, CAR_TOP + 10, LOCO_WIDTH - 30, 26, BLACK)
    pyxel.line(x + 26, CAR_TOP + 12, x + LOCO_WIDTH - 5, CAR_TOP + 12, STEEL)
    for band in (x + 40, x + 58):
        pyxel.rect(band, CAR_TOP + 10, 3, 26, GOLD)
    pyxel.rect(x + LOCO_WIDTH - 18, CAR_TOP - 6, 8, 16, BLACK)
    pyxel.rect(x + LOCO_WIDTH - 20, CAR_TOP - 9, 12, 4, SLATE)
    pyxel.rect(x + LOCO_WIDTH - 4, CAR_TOP + 30, 6, 6, RED)
    for wheel_x in (x + 34, x + 54):
        wheel(wheel_x, 8, clock * 6)
    wheel(x + 74, 5, clock * 6)


def steam(x: int, clock: int) -> None:
    for puff in range(PUFFS):
        trip = (clock * 2 + puff * PUFF_TRIP // PUFFS) % PUFF_TRIP
        pyxel.dither(1 - trip / PUFF_TRIP)
        pyxel.circ(x - trip, CAR_TOP - 16 - trip // 4, 4 + trip // 10, WHITE)
    pyxel.dither(1.0)


def platform() -> None:
    pyxel.rect(0, PLATFORM_Y, pyxel.width, PLATFORM_BOTTOM - PLATFORM_Y, SLATE)
    pyxel.line(0, PLATFORM_Y, pyxel.width, PLATFORM_Y, STEEL)
    for x in range(0, pyxel.width, 12):
        pyxel.rect(x, PLATFORM_Y + 2, 6, 2, GOLD)
    for x in range(0, pyxel.width, 40):
        pyxel.line(x, PLATFORM_Y + 6, x - 10, PLATFORM_BOTTOM, DUSK)
    pyxel.rect(LAMP_X - 1, LAMP_TOP, 3, PLATFORM_Y + 20 - LAMP_TOP, BLACK)
    pyxel.dither(0.3)
    pyxel.circ(LAMP_X, LAMP_TOP, 16, GOLD)
    pyxel.dither(1.0)
    pyxel.rect(LAMP_X - 4, LAMP_TOP - 6, 9, 9, BLACK)
    pyxel.rect(LAMP_X - 2, LAMP_TOP - 4, 5, 5, GOLD)


def draw_train(left: int, clock: int) -> None:
    carriage(left, True, clock)
    carriage(left + CAR_PITCH, False, clock)
    engine = left + 2 * CAR_PITCH
    loco(engine, clock)
    steam(engine + LOCO_WIDTH - 14, clock)
