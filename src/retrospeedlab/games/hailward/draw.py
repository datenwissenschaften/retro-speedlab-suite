import pyxel

from retrospeedlab.games.hailward.palette import CLEAR_KEY, INK
from retrospeedlab.games.hailward.sheet import FONT, SPRITE_BANK, spot
from retrospeedlab.games.shared import font
from retrospeedlab.games.shared.font import (
    ADVANCE,
    GLYPH_HEIGHT,
    GLYPH_WIDTH,
    PAPER,
    cell,
    glyph_index,
    text_width,
    write_shadowed,
)

Point = tuple[float, float]


def sprite(name: str, x: float, y: float) -> None:
    placement = spot(name)
    pyxel.blt(x, y, SPRITE_BANK, placement.x, 0, placement.width, placement.height, CLEAR_KEY)


def tinted(name: str, x: float, y: float, swaps: dict[int, int]) -> None:
    for old, new in swaps.items():
        pyxel.pal(old, new)
    sprite(name, x, y)
    pyxel.pal()


def label(x: int, y: int, text: str, color: int, scale: int) -> None:
    write_shadowed(FONT, x, y, text, (color, INK), scale)


def centered(center: int, y: int, text: str, color: int, scale: int) -> None:
    label(center - text_width(text, scale) // 2, y, text, color, scale)


def glyph(character: str, spot_at: tuple[int, int], color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset_x, offset_y = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(font.INK, color)
    pyxel.blt(spot_at[0] + offset_x, spot_at[1] + offset_y, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, PAPER, 0, scale)
    pyxel.pal()


def big_text(center: int, y: int, text: str, colors: tuple[int, int], scale: int) -> None:
    left = center - (len(text) * ADVANCE * scale - scale) // 2
    for index, character in enumerate(text):
        x = left + index * ADVANCE * scale
        glyph(character, (x + scale, y + scale), colors[1], scale)
        glyph(character, (x, y), colors[0], scale)


def glow(x: float, y: float, radius: int, color: int, alpha: float) -> None:
    pyxel.dither(alpha)
    pyxel.circ(x, y, radius, color)
    pyxel.dither(1.0)


def polygon(points: tuple[Point, ...], color: int) -> None:
    first = points[0]
    for second, third in zip(points[1:], points[2:]):
        pyxel.tri(first[0], first[1], second[0], second[1], third[0], third[1], color)
