import math

from retrospeedlab.games.deepset.body import hero_box, overlaps
from retrospeedlab.games.deepset.codes import EMBER, SOLIDS
from retrospeedlab.games.deepset.effects import burst
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.harm import hurt
from retrospeedlab.games.deepset.layout import (
    PELLET_LIFE,
    PELLET_SIZE,
    PELLET_SLOTS,
    PELLET_VX,
    PELLET_VY,
    PELLET_X,
    PELLET_Y,
    PELLETS,
)
from retrospeedlab.games.deepset.terrain import tile_at
from retrospeedlab.games.deepset.tuning import PELLET_BOX, PELLET_FRAMES, PELLET_SCALE, PELLET_SPEED, TILE
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

PELLETS_END = PELLETS + PELLET_SLOTS * PELLET_SIZE


def pellet_spot(ram: bytes | bytearray, base: int) -> tuple[int, int]:
    return word(ram, base + PELLET_X) // PELLET_SCALE, word(ram, base + PELLET_Y) // PELLET_SCALE


def launch(ram: bytearray, start: tuple[int, int], target: tuple[int, int]) -> None:
    free = [base for base in range(PELLETS, PELLETS_END, PELLET_SIZE) if not ram[base + PELLET_LIFE]]
    if not free:
        return
    base = free[0]
    dx, dy = target[0] - start[0], target[1] - start[1]
    length = max(1, math.isqrt(dx * dx + dy * dy))
    ram[base + PELLET_LIFE] = PELLET_FRAMES
    set_word(ram, base + PELLET_X, start[0] * PELLET_SCALE)
    set_word(ram, base + PELLET_Y, start[1] * PELLET_SCALE)
    set_byte(ram, base + PELLET_VX, dx * PELLET_SPEED // length)
    set_byte(ram, base + PELLET_VY, dy * PELLET_SPEED // length)


def fly(ram: bytearray, depth: Depth, base: int) -> None:
    ram[base + PELLET_LIFE] -= 1
    x = word(ram, base + PELLET_X) + signed_byte(ram, base + PELLET_VX)
    y = word(ram, base + PELLET_Y) + signed_byte(ram, base + PELLET_VY)
    set_word(ram, base + PELLET_X, max(0, x))
    set_word(ram, base + PELLET_Y, max(0, y))
    px, py = pellet_spot(ram, base)
    if tile_at(ram, depth, px // TILE, py // TILE) in SOLIDS:
        ram[base + PELLET_LIFE] = 0
        burst(ram, (px, py), EMBER, 3, 6)
        return
    half = PELLET_BOX // 2
    if overlaps((px - half, py - half, PELLET_BOX, PELLET_BOX), hero_box(ram)):
        ram[base + PELLET_LIFE] = 0
        hurt(ram)


def update_pellets(ram: bytearray, depth: Depth) -> None:
    for base in range(PELLETS, PELLETS_END, PELLET_SIZE):
        if ram[base + PELLET_LIFE]:
            fly(ram, depth, base)


def clear_pellets(ram: bytearray) -> None:
    ram[PELLETS:PELLETS_END] = bytes(PELLETS_END - PELLETS)
