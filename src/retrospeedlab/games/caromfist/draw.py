import pyxel

from retrospeedlab.games.caromfist.palette import CLEAR_KEY, INK
from retrospeedlab.games.caromfist.sheet import FONT, SPRITE_BANK, spot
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

ALL_COLORS = 16
SHADOW_HEIGHT = 4


def sprite(name: str, x: int, y: int, flipped: bool, turn: int) -> None:
    placement = spot(name)
    width = -placement.width if flipped else placement.width
    pyxel.blt(x, y, SPRITE_BANK, placement.x, placement.y, width, placement.height, CLEAR_KEY, turn)


def tinted(color: int) -> None:
    for source in range(1, ALL_COLORS):
        pyxel.pal(source, color)


def shadow(x: int, y: int, width: int, color: int) -> None:
    pyxel.dither(0.5)
    pyxel.elli(x - width // 2, y - SHADOW_HEIGHT // 2, width, SHADOW_HEIGHT, color)
    pyxel.dither(1.0)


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


def arrow(x: int, y: int, size: int, color: int) -> None:
    pyxel.rect(x - size, y - size // 3, size, size * 2 // 3 + 1, color)
    pyxel.tri(x, y - size, x, y + size, x + size, y, color)
