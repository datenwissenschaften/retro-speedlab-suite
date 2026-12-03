import pyxel

from retrospeedlab.games.quilt_night.palette import CLEAR_KEY, INK
from retrospeedlab.games.quilt_night.sheet import FONT, spot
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


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def centered_sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    sprite(name, x - placement.width // 2, y - placement.height // 2)


def big_sprite(name: str, x: int, y: int, scale: int) -> None:
    placement = spot(name)
    pyxel.blt(
        x - placement.width // 2,
        y - placement.height // 2,
        placement.bank,
        placement.x,
        placement.y,
        placement.width,
        placement.height,
        CLEAR_KEY,
        0,
        scale,
    )


def label(x: int, y: int, text: str, color: int, scale: int) -> None:
    write_shadowed(FONT, x, y, text, (color, INK), scale)


def centered(center: int, y: int, text: str, color: int, scale: int) -> None:
    label(center - text_width(text, scale) // 2, y, text, color, scale)


def right_aligned(right: int, y: int, text: str, color: int, scale: int) -> None:
    label(right - text_width(text, scale), y, text, color, scale)


def glyph(character: str, spot_xy: tuple[int, int], color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset_x, offset_y = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(font.INK, color)
    pyxel.blt(spot_xy[0] + offset_x, spot_xy[1] + offset_y, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, PAPER, 0, scale)
    pyxel.pal()


def big_text(center: int, y: int, text: str, colors: tuple[int, ...], scale: int) -> None:
    left = center - (len(text) * ADVANCE * scale - scale) // 2
    for index, character in enumerate(text):
        x = left + index * ADVANCE * scale
        glyph(character, (x + scale, y + scale), INK, scale)
        glyph(character, (x, y), colors[index % len(colors)], scale)
