import pyxel

from retrospeedlab.games.quilt_night.codes import LONE_STAR, PATTERNS
from retrospeedlab.games.quilt_night.fabric import MOSAIC_TOP, TILE, mosaic
from retrospeedlab.games.quilt_night.palette import CREAM, DUSK, GOLD, WOOD

HALF = TILE // 2
# Six blocks ring the Lone Star, which sits in the middle and is sewn last.
SLOTS = ((-HALF, -TILE), (HALF, -TILE), (TILE, 0), (HALF, TILE), (-HALF, TILE), (-TILE, 0), (0, 0))
BASTE = 4
BLINK = 16


def bare(x: float, y: float, size: float, edge: int) -> None:
    left, top = x - size / 2, y - size / 2
    pyxel.rect(left, top, size, size, DUSK)
    for step in range(0, int(size), BASTE * 2):
        pyxel.line(left + step, top, left + step + BASTE - 1, top, edge)
        pyxel.line(left + step, top + size - 1, left + step + BASTE - 1, top + size - 1, edge)
        pyxel.line(left, top + step, left, top + step + BASTE - 1, edge)
        pyxel.line(left + size - 1, top + step, left + size - 1, top + step + BASTE - 1, edge)


def sampler(x: int, y: int, scale: float, sewn: int, clock: int) -> None:
    bank, size = mosaic(), TILE * scale
    pyxel.rect(x - size * 1.5 - 2, y - size * 1.5 - 2, size * 3 + 4, size * 3 + 4, WOOD)
    for pattern in range(PATTERNS):
        dx, dy = SLOTS[pattern]
        px, py = x + dx * scale, y + dy * scale
        if pattern < sewn:
            pyxel.blt(px - HALF, py - HALF, bank, pattern * TILE, MOSAIC_TOP, TILE, TILE, None, scale=scale)
        else:
            star_blinks = pattern == LONE_STAR and clock // BLINK % 2
            bare(px, py, size, GOLD if star_blinks else CREAM)
