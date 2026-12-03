import pyxel

from retrospeedlab.games.quilt_night.cloth import ROW_MASK, cloth_bits, row_masks
from retrospeedlab.games.quilt_night.fabric import CLOTH_BANK, CLOTH_SPOT, CLOTH_TILE, field_fabric
from retrospeedlab.games.quilt_night.layout import CLOTH_BYTES, FLASH, FRESH
from retrospeedlab.games.quilt_night.palette import CREAM, GOLD, INK, WOOD
from retrospeedlab.games.quilt_night.quilt import Quilt
from retrospeedlab.games.quilt_night.tuning import (
    CELL,
    COLUMNS,
    FIELD_HEIGHT,
    FIELD_LEFT,
    FIELD_TOP,
    FIELD_WIDTH,
    FLASH_FRAMES,
    ROWS,
)
from retrospeedlab.games.shared.ram import Memory

BINDING = 4
BINDING_STITCH = 6
EDGE_BITS = (1 << COLUMNS + 1) - 1
FLASH_STRENGTH = 0.85


def runs(mask: int) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    column = 0
    while mask:
        skip = (mask & -mask).bit_length() - 1
        mask >>= skip
        column += skip
        length = (~mask & mask + 1).bit_length() - 1
        found.append((column, length))
        mask >>= length
        column += length
    return found


def bit_columns(mask: int) -> list[int]:
    columns: list[int] = []
    while mask:
        low = mask & -mask
        columns.append(low.bit_length() - 1)
        mask ^= low
    return columns


def draw_binding() -> None:
    left, top = FIELD_LEFT - BINDING, FIELD_TOP - BINDING
    width, height = FIELD_WIDTH + 2 * BINDING, FIELD_HEIGHT + 2 * BINDING
    pyxel.rect(left, top, width, height, WOOD)
    pyxel.rectb(left, top, width, height, INK)
    for x in range(left + 3, left + width - 3, BINDING_STITCH):
        pyxel.line(x, top + 1, x + 2, top + 1, CREAM)
        pyxel.line(x, top + height - 2, x + 2, top + height - 2, CREAM)
    for y in range(top + 3, top + height - 3, BINDING_STITCH):
        pyxel.line(left + 1, y, left + 1, y + 2, CREAM)
        pyxel.line(left + width - 2, y, left + width - 2, y + 2, CREAM)


def draw_night_cloth() -> None:
    for y in range(0, FIELD_HEIGHT, CLOTH_TILE):
        for x in range(0, FIELD_WIDTH, CLOTH_TILE):
            pyxel.blt(FIELD_LEFT + x, FIELD_TOP + y, CLOTH_BANK, *CLOTH_SPOT, CLOTH_TILE, CLOTH_TILE)


def draw_sewn(masks: list[int], pattern: int) -> None:
    bank = field_fabric(pattern)
    for row, mask in enumerate(masks):
        for column, count in runs(mask):
            x, y = column * CELL, row * CELL
            pyxel.blt(FIELD_LEFT + x, FIELD_TOP + y, bank, x, y, count * CELL, CELL)


def draw_fresh(ram: Memory) -> None:
    if not ram[FLASH]:
        return
    fresh = row_masks(int.from_bytes(ram[FRESH : FRESH + CLOTH_BYTES], "little"))
    pyxel.dither(FLASH_STRENGTH * ram[FLASH] / FLASH_FRAMES)
    for row, mask in enumerate(fresh):
        for column, count in runs(mask):
            pyxel.rect(FIELD_LEFT + column * CELL, FIELD_TOP + row * CELL, count * CELL, CELL, CREAM)
    pyxel.dither(1.0)


def draw_seams(masks: list[int], color: int) -> None:
    for row in range(ROWS + 1):
        above = masks[row - 1] if row else ROW_MASK
        below = masks[row] if row < ROWS else ROW_MASK
        y = FIELD_TOP + row * CELL
        for column, count in runs(above ^ below):
            pyxel.line(FIELD_LEFT + column * CELL, y, FIELD_LEFT + (column + count) * CELL, y, color)
    for row, mask in enumerate(masks):
        extended = mask << 1 | 1 | 1 << COLUMNS + 1
        y = FIELD_TOP + row * CELL
        for column in bit_columns((extended ^ extended >> 1) & EDGE_BITS):
            pyxel.line(FIELD_LEFT + column * CELL, y, FIELD_LEFT + column * CELL, y + CELL, color)


def draw_field(ram: Memory, quilt: Quilt) -> None:
    masks = row_masks(cloth_bits(ram))
    draw_binding()
    draw_night_cloth()
    draw_sewn(masks, quilt.pattern)
    draw_fresh(ram)
    draw_seams(masks, GOLD)
