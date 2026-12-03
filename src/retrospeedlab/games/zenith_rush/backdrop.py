import pyxel

from retrospeedlab.games.zenith_rush.palette import (
    BLUE,
    CYAN,
    DUSK,
    GREEN,
    ORANGE,
    ORCHID,
    PEACH,
    SILVER,
    STEEL,
    TEAL,
    VIOLET,
    VOID,
    WHITE,
    YELLOW,
)
from retrospeedlab.games.zenith_rush.sheet import spot
from retrospeedlab.games.zenith_rush.themes import NEBULA_COLOURS, NO_PIECE, Theme

SCREEN_WIDTH, SCREEN_HEIGHT = 256, 240
WRAP = 256
SPECKS = 36
PIECES = 5
PIECE_SPAN = 96
RAIN = 28
NEBULAE = ((60, 70, 34), (190, 150, 46), (110, 210, 28))
STREAK_SCALE = 32
FAST_SPEED = 400
HASH_MULTIPLIER = 2654435761
HASH_MASK = 0xFFFF
CALM = {
    WHITE: VIOLET,
    PEACH: VIOLET,
    VIOLET: DUSK,
    GREEN: TEAL,
    SILVER: STEEL,
    STEEL: DUSK,
    ORCHID: VIOLET,
    YELLOW: ORANGE,
    CYAN: BLUE,
}
GRADIENT = (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)
GRADIENT_TOP = 112
GRADIENT_STEP = 14
NEBULA_ALPHA = 0.2


def scatter(index: int, salt: int) -> int:
    return ((index + 1) * HASH_MULTIPLIER + salt * 40503) >> 7 & HASH_MASK


def draw_sky(theme: Theme) -> None:
    top, bottom = theme.sky
    pyxel.cls(top)
    if top == bottom:
        return
    for step, alpha in enumerate(GRADIENT):
        pyxel.dither(alpha)
        y = GRADIENT_TOP + step * GRADIENT_STEP
        pyxel.rect(0, y, SCREEN_WIDTH, SCREEN_HEIGHT - y, bottom)
    pyxel.dither(1.0)


def draw_nebula(frame: int) -> None:
    for index, (x, y, radius) in enumerate(NEBULAE):
        drift = frame // 16 % 4
        pyxel.dither(NEBULA_ALPHA)
        pyxel.circ(x + drift, y, radius, NEBULA_COLOURS[index % len(NEBULA_COLOURS)])
        pyxel.circ(x - radius // 3, y + radius // 4, radius * 2 // 3, NEBULA_COLOURS[(index + 1) % len(NEBULA_COLOURS)])
    pyxel.dither(1.0)


def draw_specks(theme: Theme, scroll: int, speed: int) -> None:
    far, near = theme.specks
    streak = max(1, speed // STREAK_SCALE)
    near = near if speed < FAST_SPEED else SILVER
    for index in range(SPECKS):
        x = scatter(index, 1) % SCREEN_WIDTH
        layer = index % 3
        rate = (1, 2, 4)[layer]
        y = (scatter(index, 2) + scroll * rate // 4) % WRAP - 8
        if layer == 2:
            pyxel.line(x, y, x, y + streak, near)
        else:
            pyxel.pset(x, y, far if layer else near)


def draw_pieces(name: str, scroll: int, rate: int, salt: int) -> None:
    if name == NO_PIECE:
        return
    piece = spot(name)
    span = PIECES * PIECE_SPAN
    for source, target in CALM.items():
        pyxel.pal(source, target)
    for index in range(PIECES):
        x = scatter(index, salt) % (SCREEN_WIDTH + piece.width) - piece.width // 2
        y = (index * PIECE_SPAN + scroll * rate // 4) % span - piece.height
        pyxel.blt(x, y, piece.bank, piece.x, piece.y, piece.width, piece.height, VOID)
    pyxel.pal()


def draw_rain(scroll: int, frame: int) -> None:
    for index in range(RAIN):
        x = (scatter(index, 9) + frame * 2) % SCREEN_WIDTH
        y = (scatter(index, 10) + frame * 7 + scroll) % (SCREEN_HEIGHT + 20) - 10
        pyxel.line(x, y, x - 2, y + 7, STEEL)


def draw_backdrop(theme: Theme, scroll: int, speed: int, frame: int) -> None:
    draw_sky(theme)
    if theme.nebula:
        draw_nebula(frame)
    draw_specks(theme, scroll, speed)
    draw_pieces(theme.far_piece, scroll, 2, 3)
    if theme.rain:
        draw_rain(scroll, frame)
    draw_pieces(theme.near_piece, scroll, 4, 5)
