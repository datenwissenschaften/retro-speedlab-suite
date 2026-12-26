import pyxel

from retrospeedlab.games.shared.lab import draw_stars
from retrospeedlab.games.zenith_rush.cast import CLOSE, HERO, LAB_INK, blit
from retrospeedlab.games.zenith_rush.palette import (
    DUSK,
    NAVY,
    ORANGE,
    PEACH,
    SILVER,
    STEEL,
    VIOLET,
    VOID,
    WHITE,
    YELLOW,
)

DECK_Y, DECK_BOTTOM = 172, 200
WALL_LEFT, WALL_TOP = 168, 64
HOUSE_WINDOW = (196, 92, 36, 30)
MOON = (40, 58)
CHAIR_X = 124
CHAIR_TOP, SEAT_Y = 118, 163
ADA_SEAT = (CHAIR_X, DECK_Y)
TABLE_X, TABLE_TOP = 160, 150
SCOPE_EYE, SCOPE_TIP, SCOPE_HEAD = (116, 140), (66, 100), (100, 130)
SHOOTING_STAR_EVERY, SHOOTING_STAR_TRIP = 150, 24


def sky(clock: int) -> None:
    pyxel.cls(NAVY)
    pyxel.dither(0.5)
    pyxel.rect(0, 110, pyxel.width, DECK_Y - 110, DUSK)
    pyxel.dither(1.0)
    draw_stars(LAB_INK, 0, 0, WALL_LEFT, 120, clock)
    draw_stars(LAB_INK, 60, 8, 180, 60, clock + 5)
    pyxel.circ(*MOON, 9, PEACH)
    pyxel.circ(MOON[0] + 4, MOON[1] - 2, 8, NAVY)
    trip = clock % SHOOTING_STAR_EVERY
    if trip < SHOOTING_STAR_TRIP:
        x, y = 150 - trip * 4, 20 + trip
        pyxel.line(x, y, x + 10, y - 3, WHITE)
        pyxel.pset(x, y, YELLOW)


def house() -> None:
    pyxel.rect(WALL_LEFT, WALL_TOP, pyxel.width - WALL_LEFT, DECK_Y - WALL_TOP, DUSK)
    for y in range(WALL_TOP + 6, DECK_Y, 8):
        pyxel.line(WALL_LEFT, y, pyxel.width, y, VIOLET)
    pyxel.tri(WALL_LEFT - 14, WALL_TOP, pyxel.width + 20, WALL_TOP, pyxel.width + 20, WALL_TOP - 26, VOID)
    pyxel.line(WALL_LEFT - 14, WALL_TOP, pyxel.width, WALL_TOP - 23, STEEL)
    x, y, width, height = HOUSE_WINDOW
    pyxel.rect(x - 3, y - 3, width + 6, height + 6, VOID)
    pyxel.rect(x, y, width, height, YELLOW)
    pyxel.dither(0.5)
    pyxel.rect(x + 3, y + 3, width - 6, height - 6, PEACH)
    pyxel.dither(1.0)
    pyxel.rect(x + width // 2 - 1, y, 3, height, VOID)
    pyxel.rect(x, y + height // 2 - 1, width, 3, VOID)
    pyxel.rect(x - 5, y + height + 3, width + 10, 3, ORANGE)


def deck() -> None:
    pyxel.rect(0, DECK_Y, pyxel.width, DECK_BOTTOM - DECK_Y, VIOLET)
    pyxel.line(0, DECK_Y, pyxel.width, DECK_Y, SILVER)
    for y in range(DECK_Y + 7, DECK_BOTTOM, 7):
        pyxel.line(0, y, pyxel.width, y, DUSK)
    pyxel.rect(0, DECK_BOTTOM, pyxel.width, pyxel.height - DECK_BOTTOM, VOID)
    pyxel.rect(0, 142, WALL_LEFT - 70, 3, STEEL)
    for post in range(4, WALL_LEFT - 70, 18):
        pyxel.rect(post, 142, 3, DECK_Y - 142, STEEL)


def telescope(shake: int, clock: int) -> None:
    eye, tip, head = SCOPE_EYE, (SCOPE_TIP[0], SCOPE_TIP[1] + shake), SCOPE_HEAD
    for leg in (-12, 0, 12):
        pyxel.line(head[0], head[1], head[0] + leg, DECK_Y, STEEL)
    for width in range(4):
        pyxel.line(eye[0], eye[1] - width, tip[0], tip[1] - width, YELLOW if width else ORANGE)
    pyxel.circ(tip[0], tip[1] - 2, 3, ORANGE)
    pyxel.pset(tip[0] - 1, tip[1] - 3, WHITE if clock // 8 % 2 else PEACH)


def chair(left: bool) -> None:
    back = CHAIR_X + 18 if left else CHAIR_X - 22
    pyxel.rect(back, CHAIR_TOP, 4, SEAT_Y - CHAIR_TOP + 4, ORANGE)
    pyxel.line(back + 1, CHAIR_TOP, back + 1, SEAT_Y, YELLOW)
    pyxel.rect(CHAIR_X - 20, SEAT_Y, 42, 4, ORANGE)
    pyxel.line(CHAIR_X - 20, SEAT_Y, CHAIR_X + 21, SEAT_Y, YELLOW)
    for leg in (CHAIR_X - 18, CHAIR_X + 17):
        pyxel.rect(leg, SEAT_Y + 4, 2, DECK_Y - SEAT_Y - 6, ORANGE)
    pyxel.line(CHAIR_X - 26, DECK_Y - 4, CHAIR_X + 26, DECK_Y - 4, ORANGE)
    pyxel.line(CHAIR_X - 28, DECK_Y - 6, CHAIR_X - 26, DECK_Y - 4, ORANGE)
    pyxel.line(CHAIR_X + 26, DECK_Y - 4, CHAIR_X + 28, DECK_Y - 6, ORANGE)


def radio_table(on: bool, clock: int) -> None:
    pyxel.rect(TABLE_X - 14, TABLE_TOP, 28, 3, ORANGE)
    pyxel.rect(TABLE_X - 2, TABLE_TOP + 3, 4, DECK_Y - TABLE_TOP - 3, ORANGE)
    pyxel.rect(TABLE_X - 8, DECK_Y - 2, 16, 2, ORANGE)
    blit("Radio on" if on and clock // 6 % 2 else "Radio", TABLE_X, TABLE_TOP, False, HERO)


def ada(name: str, left: bool) -> None:
    chair(left)
    blit(name, *ADA_SEAT, left, CLOSE)


def porch(clock: int) -> None:
    sky(clock)
    house()
    deck()
