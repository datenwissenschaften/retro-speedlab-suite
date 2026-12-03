import pyxel

from retrospeedlab.games.floeporter.palette import CLEAR_KEY, DEEP, INK, SEA, WAVE
from retrospeedlab.games.floeporter.sheet import FONT, spot
from retrospeedlab.games.floeporter.tuning import SCREEN_HEIGHT, SCREEN_WIDTH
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

WAVE_ROW = 12
WAVE_GAP = 24
WAVE_LENGTH = 6
WAVE_DRIFT = 4


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def flipped(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, -placement.width, placement.height, CLEAR_KEY)


def big_sprite(name: str, x: int, y: int, scale: int) -> None:
    placement = spot(name)
    offset_x, offset_y = (scale - 1) * placement.width // 2, (scale - 1) * placement.height // 2
    pyxel.blt(
        x + offset_x,
        y + offset_y,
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


def sea(frame: int) -> None:
    pyxel.cls(DEEP)
    for row, y in enumerate(range(WAVE_ROW // 2, SCREEN_HEIGHT, WAVE_ROW)):
        shift = (frame // WAVE_DRIFT + row * 7) % WAVE_GAP
        for x in range(-WAVE_GAP + shift, SCREEN_WIDTH, WAVE_GAP):
            pyxel.line(x, y, x + WAVE_LENGTH, y, SEA if row % 2 else WAVE)


def glyph(character: str, spot_xy: tuple[int, int], color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset_x, offset_y = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(font.INK, color)
    pyxel.blt(spot_xy[0] + offset_x, spot_xy[1] + offset_y, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, PAPER, 0, scale)
    pyxel.pal()


def big_text(center: int, y: int, text: str, colors: tuple[int, int], scale: int) -> None:
    left = center - (len(text) * ADVANCE * scale - scale) // 2
    for index, character in enumerate(text):
        x = left + index * ADVANCE * scale
        glyph(character, (x + scale, y + scale), colors[1], scale)
        glyph(character, (x, y), colors[0], scale)
