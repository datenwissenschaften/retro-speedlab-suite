import pyxel

from retrospeedlab.games.keytooth.palette import (
    BONE,
    BRASS,
    CLEAR_KEY,
    CYAN,
    GOLD,
    INK,
    MIST,
    ORANGE,
    PLUM,
    ROSE,
    RUST,
    STONE,
)
from retrospeedlab.games.keytooth.sheet import spot

KEY_COLORS = (GOLD, MIST, ORANGE, CYAN, BRASS, ROSE, BONE)
SPREAD = 18
SWAY = 9
BOARD_EDGE = 3


def nail(x: int, y: int) -> None:
    pyxel.rect(x - 1, y - 1, 3, 3, STONE)
    pyxel.pset(x - 1, y - 1, MIST)


def board(left: int, top: int, width: int, height: int) -> None:
    pyxel.rect(left - 1, top - 1, width + 2, height + 2, INK)
    pyxel.rect(left, top, width, height, RUST)
    for plank in range(top + 6, top + height, 7):
        pyxel.line(left, plank, left + width - 1, plank, PLUM)
    pyxel.rect(left, top, width, BOARD_EDGE, BRASS)


def one_key(x: float, y: float, angle: float, size: int, color: int) -> None:
    placement = spot("Ring key")
    half = placement.height * size // 2 - size
    centre_x, centre_y = x + pyxel.sin(angle) * half, y + pyxel.cos(angle) * half
    pyxel.pal(BONE, color)
    pyxel.blt(
        centre_x - placement.width / 2,
        centre_y - placement.height / 2,
        placement.bank,
        placement.x,
        placement.y,
        placement.width,
        placement.height,
        CLEAR_KEY,
        rotate=-angle,
        scale=size,
    )
    pyxel.pal()


def key_ring(x: int, y: int, size: int, clock: int, keys: int) -> None:
    radius = 5 * size
    swing = pyxel.sin(clock * 5) * SWAY
    centre_y = y + radius
    order = sorted(range(keys), key=lambda index: -abs(index - (keys - 1) / 2))
    for index in order:
        turn = swing + (index - (keys - 1) / 2) * SPREAD + pyxel.sin(clock * 11 + index * 50) * 4
        bx, by = x + pyxel.sin(turn) * radius, centre_y + pyxel.cos(turn) * radius
        one_key(bx, by, turn, size, KEY_COLORS[index % len(KEY_COLORS)])
    for ring in range(size):
        pyxel.circb(x, centre_y, radius - ring, GOLD)
    pyxel.pset(x, y, BONE)


def jingle(x: int, y: int, clock: int, color: int) -> None:
    if clock // 4 % 3:
        return
    for dx, dy in ((-10, -2), (11, 4), (-6, 12), (8, -8)):
        pyxel.pset(x + dx + clock % 3, y + dy, color)
