import pyxel

from retrospeedlab.games.windrung.palette import DEEP, GOLD, LEAF, MIST, SLATE, STEEL, WHITE
from retrospeedlab.games.windrung.tuning import FIELD_HEIGHT, SCREEN_WIDTH

HORIZON_SHADE = 0.4
PARALLAX = 3
SPAN = SCREEN_WIDTH + 64


def drift(left: int, period: int) -> int:
    return left // PARALLAX % period


def hills(left: int, clock: int) -> None:
    shift = drift(left, 128)
    for x in range(0, SCREEN_WIDTH, 2):
        phase = (x + shift) % 128
        height = 24 + abs(phase - 64) // 2
        pyxel.line(x, FIELD_HEIGHT - height, x + 1, FIELD_HEIGHT, LEAF)


def roofs(left: int, clock: int) -> None:
    shift = drift(left, SPAN)
    for index in range(8):
        x = (index * 47 - shift) % SPAN - 32
        height = 40 + index * 23 % 50
        pyxel.rect(x, FIELD_HEIGHT - height, 34, height, SLATE)
        pyxel.tri(
            x - 2, FIELD_HEIGHT - height, x + 36, FIELD_HEIGHT - height, x + 17, FIELD_HEIGHT - height - 12, SLATE
        )
        pyxel.rect(x + 24, FIELD_HEIGHT - height - 16, 5, 10, SLATE)
        puff = clock // 8 % 12
        pyxel.circ(x + 26, FIELD_HEIGHT - height - 20 - puff, 2 + puff // 4, MIST)


def sea(left: int, clock: int) -> None:
    pyxel.rect(0, FIELD_HEIGHT - 40, SCREEN_WIDTH, 40, DEEP)
    x = SCREEN_WIDTH - 50 - drift(left, SPAN)
    pyxel.rect(x - 4, FIELD_HEIGHT - 90, 9, 50, WHITE)
    pyxel.rect(x - 4, FIELD_HEIGHT - 74, 9, 6, DEEP)
    pyxel.rect(x - 5, FIELD_HEIGHT - 96, 11, 6, GOLD)
    sweep = clock // 6 % 4
    pyxel.tri(
        x, FIELD_HEIGHT - 93, x - 50 + sweep * 30, FIELD_HEIGHT - 110, x - 40 + sweep * 30, FIELD_HEIGHT - 80, GOLD
    )


def anvils(left: int, clock: int) -> None:
    shift = drift(left, SPAN)
    for index in range(4):
        x = (index * 97 - shift) % SPAN - 32
        top = 20 + index * 37 % 60
        pyxel.elli(x - 30, top, 90, 26, SLATE)
        pyxel.elli(x - 10, top - 14, 50, 24, SLATE)
        pyxel.elli(x - 40, top + 14, 110, 22, STEEL)


def peaks(left: int, clock: int) -> None:
    shift = drift(left, SPAN)
    for index in range(6):
        x = (index * 61 - shift) % SPAN - 32
        height = 70 + index * 29 % 50
        top = FIELD_HEIGHT - height
        pyxel.tri(x - 40, FIELD_HEIGHT, x + 40, FIELD_HEIGHT, x, top, STEEL)
        pyxel.tri(x - 10, top + 20, x + 10, top + 20, x, top, WHITE)


def vortex(left: int, clock: int) -> None:
    center = SCREEN_WIDTH // 2 - drift(left, 64) + 32
    for ring in range(5):
        width = 60 + ring * 40
        height = 20 + ring * 14
        pyxel.ellib(center - width // 2, FIELD_HEIGHT // 2 - height // 2, width, height, SLATE if ring % 2 else STEEL)


HILLS, ROOFS, SEA, ANVILS, PEAKS, VORTEX = range(6)
HORIZONS = (hills, roofs, sea, anvils, peaks, vortex)


def draw_horizon(horizon: int, left: int, clock: int) -> None:
    pyxel.dither(HORIZON_SHADE)
    HORIZONS[horizon](left, clock)
    pyxel.dither(1.0)
