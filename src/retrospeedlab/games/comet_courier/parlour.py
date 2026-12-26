import pyxel

from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BLUE,
    BROWN,
    COMET,
    DUSK,
    EMBER,
    GOLD,
    RED,
    ROSE,
    SKIN,
    VIOLET,
    WHITE,
)

WALL_TOP, PANEL_TOP, ROOM_FLOOR = 40, 150, 176
STRIPE_EVERY = 16
WINDOW_LEFT, WINDOW_TOP, WINDOW_SIZE = 22, 56, (60, 60)
DAWN = (ROSE, ROSE, EMBER, EMBER, GOLD)
ROOFS = ((0, 8), (12, 4), (20, 10), (34, 6), (44, 12), (54, 5))
PHOTO_LEFT, PHOTO_TOP = 132, 62
CLOCK_X, CLOCK_Y, CLOCK_RADIUS = 228, 70, 11
CASE_TOP, CASE_HEIGHT, SWING = 86, 30, 18
TABLE_LEFT, TABLE_RIGHT, TABLE_TOP = 82, 196, 146
CHAIR_TOP, SEAT_TOP = 100, 144
CHAIRS = (64, 216)
MINUTE_DEGREES, HOUR_DEGREES = 6, 30


def wallpaper(stripe: int) -> None:
    pyxel.rect(0, WALL_TOP, pyxel.width, ROOM_FLOOR - WALL_TOP, DUSK)
    for x in range(STRIPE_EVERY // 2, pyxel.width, STRIPE_EVERY):
        pyxel.rect(x, WALL_TOP, 2, PANEL_TOP - WALL_TOP, stripe)
    pyxel.rect(0, PANEL_TOP, pyxel.width, ROOM_FLOOR - PANEL_TOP, BROWN)
    pyxel.line(0, PANEL_TOP, pyxel.width, PANEL_TOP, GOLD)
    for x in range(0, pyxel.width, 32):
        pyxel.rectb(x + 4, PANEL_TOP + 6, 24, ROOM_FLOOR - PANEL_TOP - 12, BLACK)
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, BROWN)
    pyxel.line(0, ROOM_FLOOR, pyxel.width, ROOM_FLOOR, BLACK)
    for y in range(ROOM_FLOOR + 10, pyxel.height, 10):
        pyxel.line(0, y, pyxel.width, y, BLACK)


def window() -> None:
    width, height = WINDOW_SIZE
    pyxel.rect(WINDOW_LEFT - 4, WINDOW_TOP - 4, width + 8, height + 8, BROWN)
    band = height // len(DAWN) + 1
    for index, color in enumerate(DAWN):
        pyxel.rect(WINDOW_LEFT, WINDOW_TOP + index * band, width, min(band, height - index * band), color)
    pyxel.circ(WINDOW_LEFT + 40, WINDOW_TOP + height - 6, 7, WHITE)
    for x, rise in ROOFS:
        pyxel.rect(WINDOW_LEFT + x, WINDOW_TOP + height - rise, 10, rise, BLACK)
    pyxel.rect(WINDOW_LEFT + width // 2 - 1, WINDOW_TOP, 3, height, BROWN)
    pyxel.rect(WINDOW_LEFT, WINDOW_TOP + height // 2 - 1, width, 3, BROWN)
    pyxel.rect(WINDOW_LEFT - 8, WINDOW_TOP + height + 4, width + 16, 4, GOLD)
    for side in (WINDOW_LEFT - 10, WINDOW_LEFT + width + 2):
        pyxel.rect(side, WINDOW_TOP - 8, 8, height + 12, RED)
        pyxel.line(side + 2, WINDOW_TOP - 8, side + 2, WINDOW_TOP + height + 3, ROSE)
    pyxel.rect(WINDOW_LEFT - 12, WINDOW_TOP - 10, width + 24, 3, GOLD)


def photo() -> None:
    pyxel.rect(PHOTO_LEFT, PHOTO_TOP, 18, 22, GOLD)
    pyxel.rect(PHOTO_LEFT + 2, PHOTO_TOP + 2, 14, 18, COMET)
    pyxel.rect(PHOTO_LEFT + 5, PHOTO_TOP + 13, 8, 7, RED)
    pyxel.circ(PHOTO_LEFT + 9, PHOTO_TOP + 9, 3, SKIN)
    pyxel.rect(PHOTO_LEFT + 6, PHOTO_TOP + 5, 7, 2, BROWN)
    pyxel.pset(PHOTO_LEFT + 10, PHOTO_TOP + 9, BLACK)
    pyxel.line(PHOTO_LEFT + 9, PHOTO_TOP, PHOTO_LEFT + 9, PHOTO_TOP - 4, BLACK)


def hand(degrees: int, length: int, color: int) -> None:
    pyxel.line(CLOCK_X, CLOCK_Y, CLOCK_X + pyxel.sin(degrees) * length, CLOCK_Y - pyxel.cos(degrees) * length, color)


def wall_clock(hour: int, minute: int, clock: int) -> None:
    pyxel.rect(CLOCK_X - 9, CASE_TOP - 4, 18, CASE_HEIGHT, BROWN)
    pyxel.rect(CLOCK_X - 6, CASE_TOP, 12, CASE_HEIGHT - 8, BLACK)
    swing = pyxel.sin(clock * 4) * SWING
    bob_x, bob_y = CLOCK_X + pyxel.sin(swing) * 16, CASE_TOP - 2 + pyxel.cos(swing) * 16
    pyxel.line(CLOCK_X, CASE_TOP - 2, bob_x, bob_y, GOLD)
    pyxel.circ(bob_x, bob_y, 3, GOLD)
    pyxel.circ(CLOCK_X, CLOCK_Y, CLOCK_RADIUS + 3, BROWN)
    pyxel.circ(CLOCK_X, CLOCK_Y, CLOCK_RADIUS, WHITE)
    for tick in range(0, 360, HOUR_DEGREES):
        pyxel.pset(CLOCK_X + pyxel.sin(tick) * 9, CLOCK_Y - pyxel.cos(tick) * 9, BLACK)
    hand(hour * HOUR_DEGREES + minute // 2, 5, BLACK)
    hand(minute * MINUTE_DEGREES, 8, BLUE)
    pyxel.pset(CLOCK_X, CLOCK_Y, RED)


def chair(x: int) -> None:
    pyxel.rect(x - 15, CHAIR_TOP, 30, 5, BROWN)
    pyxel.line(x - 15, CHAIR_TOP, x + 14, CHAIR_TOP, GOLD)
    for post in (x - 15, x + 11):
        pyxel.rect(post, CHAIR_TOP, 4, ROOM_FLOOR - CHAIR_TOP, BROWN)
    for rail in (CHAIR_TOP + 12, CHAIR_TOP + 24):
        pyxel.rect(x - 11, rail, 22, 3, BROWN)


def seat(x: int) -> None:
    pyxel.rect(x - 17, SEAT_TOP, 34, 6, BROWN)
    pyxel.line(x - 17, SEAT_TOP, x + 16, SEAT_TOP, GOLD)
    for leg in (x - 15, x + 12):
        pyxel.rect(leg, SEAT_TOP + 6, 3, ROOM_FLOOR - SEAT_TOP - 6, BROWN)


def draw_parlour(warm: bool, hour: int, minute: int, clock: int) -> None:
    pyxel.cls(BLACK)
    wallpaper(ROSE if warm else VIOLET)
    window()
    photo()
    wall_clock(hour, minute, clock)
    for x in CHAIRS:
        chair(x)


def table() -> None:
    pyxel.rect(TABLE_LEFT - 4, TABLE_TOP, TABLE_RIGHT - TABLE_LEFT + 8, 4, BROWN)
    pyxel.line(TABLE_LEFT - 4, TABLE_TOP, TABLE_RIGHT + 3, TABLE_TOP, GOLD)
    pyxel.rect(TABLE_LEFT - 2, TABLE_TOP + 4, TABLE_RIGHT - TABLE_LEFT + 4, ROOM_FLOOR - TABLE_TOP - 4, WHITE)
    for x in range(TABLE_LEFT + 2, TABLE_RIGHT, 8):
        pyxel.rect(x, ROOM_FLOOR - 6, 4, 4, ROSE)
    pyxel.line(TABLE_LEFT - 2, TABLE_TOP + 4, TABLE_RIGHT + 1, TABLE_TOP + 4, SKIN)


def tea_steam(x: int, y: int, clock: int) -> None:
    for wisp in range(2):
        for step in range(6):
            sway = round(pyxel.sin((clock + step * 12) * 6 + wisp * 140) * 2)
            pyxel.pset(x + wisp * 3 + sway, y - step * 2 - (clock // 4 + wisp * 2) % 2, WHITE)
