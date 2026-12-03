import pyxel

from retrospeedlab.games.sumspire.palette import (
    BLUE,
    BROWN,
    DUSK,
    GOLD,
    LIME,
    MINT,
    MIST,
    NIGHT,
    ORANGE,
    PLUM,
    RED,
    STONE,
    TEAL,
    WHITE,
)
from retrospeedlab.games.sumspire.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT

ANCHORS = (64, 128, 192)
MIDDLE = PLAYFIELD_TOP + VIEW_HEIGHT // 2
SWING = 24
TURN = 6
RISE = 3
TEETH = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))


def vines(x: int, frame: int) -> None:
    for strand in range(5):
        sx = x - 30 + strand * 15
        length = 30 + strand * 17 % 40
        sway = (frame // SWING + strand) % 2
        pyxel.line(sx, PLAYFIELD_TOP, sx + sway, PLAYFIELD_TOP + length, TEAL)
        for leaf in range(PLAYFIELD_TOP + 6, PLAYFIELD_TOP + length, 8):
            pyxel.pset(sx + sway + (leaf // 8 % 2 * 2 - 1), leaf, LIME)
    pyxel.rect(x - 12, MIDDLE + 20, 24, 30, STONE)
    pyxel.rect(x - 16, MIDDLE + 46, 32, 6, DUSK)
    pyxel.elli(x - 14, MIDDLE - 2, 28, 24, STONE)
    pyxel.circ(x - 6, MIDDLE + 6, 3, NIGHT)
    pyxel.circ(x + 6, MIDDLE + 6, 3, NIGHT)
    pyxel.line(x - 14, MIDDLE + 14, x - 10, MIDDLE + 40, TEAL)


def lanterns(x: int, frame: int) -> None:
    sway = frame // SWING % 2
    for index, lx in enumerate(range(16, SCREEN_WIDTH, 32)):
        sag = 10 - abs(lx - SCREEN_WIDTH // 2) // 16
        pyxel.line(lx, PLAYFIELD_TOP + 4 + sag, lx + 32, PLAYFIELD_TOP + 4 + 10 - abs(lx + 32 - 128) // 16, BROWN)
        pyxel.line(lx, PLAYFIELD_TOP + 4 + sag, lx + sway, PLAYFIELD_TOP + 10 + sag, BROWN)
        pyxel.elli(lx - 3 + sway, PLAYFIELD_TOP + 10 + sag, 7, 9, ORANGE if index % 2 else RED)
        pyxel.pset(lx + sway, PLAYFIELD_TOP + 14 + sag, GOLD)
    pyxel.tri(x - 14, MIDDLE + 6, x + 14, MIDDLE + 6, x, MIDDLE - 18, BROWN)
    pyxel.rect(x - 16, MIDDLE + 4, 33, 4, GOLD)
    pyxel.circ(x, MIDDLE + 10, 3, GOLD)


def frost(x: int, frame: int) -> None:
    for spike in range(8, SCREEN_WIDTH, 12):
        length = 6 + spike * 7 % 11
        pyxel.tri(spike - 3, PLAYFIELD_TOP, spike + 3, PLAYFIELD_TOP, spike, PLAYFIELD_TOP + length, MIST)
    pyxel.circ(x, MIDDLE, 22, DUSK)
    pyxel.circb(x, MIDDLE, 22, MIST)
    for dx, dy in TEETH[:4]:
        pyxel.line(x - dx * 16, MIDDLE - dy * 16, x + dx * 16, MIDDLE + dy * 16, WHITE)
    pyxel.circ(x, MIDDLE, 3, MINT)
    twinkle = frame // SWING % 4
    pyxel.pset(x - 12 + twinkle * 6, MIDDLE - 14 + twinkle * 3, WHITE)


def gear(x: int, y: int, radius: int, turn: int, color: int) -> None:
    for index, (dx, dy) in enumerate(TEETH):
        if (index + turn) % 2 == 0:
            pyxel.rect(x + dx * radius - 2, y + dy * radius - 2, 5, 5, color)
    pyxel.circ(x, y, radius - 2, color)
    pyxel.circ(x, y, radius // 3, NIGHT)


def gears(x: int, frame: int) -> None:
    turn = frame // TURN
    gear(x - 14, MIDDLE - 8, 20, turn, STONE)
    gear(x + 20, MIDDLE + 20, 13, turn + 1, DUSK)
    swing = frame // SWING % 4
    bob = (0, 6, 0, -6)[swing]
    pyxel.line(x + 44, PLAYFIELD_TOP, x + 44 + bob, MIDDLE + 30, GOLD)
    pyxel.circ(x + 44 + bob, MIDDLE + 34, 5, GOLD)


def hearth(x: int, frame: int) -> None:
    bottom = PLAYFIELD_TOP + VIEW_HEIGHT
    pyxel.rect(x - 34, bottom - 60, 68, 60, NIGHT)
    pyxel.circ(x, bottom - 60, 34, NIGHT)
    pyxel.rect(x - 26, bottom - 40, 52, 40, PLUM)
    pyxel.circ(x, bottom - 40, 26, PLUM)
    for coal in range(6):
        pyxel.circ(x - 20 + coal * 8, bottom - 6, 4, ORANGE if (frame // 8 + coal) % 3 else GOLD)
    for ember in range(6):
        ey = bottom - 20 - (frame * RISE // 4 + ember * 31) % 160
        pyxel.pset(x - 30 + ember * 12 + ember % 3, ey, ORANGE if ember % 2 else GOLD)


def banners(x: int, frame: int) -> None:
    for left in (24, SCREEN_WIDTH - 48):
        pyxel.rect(left, PLAYFIELD_TOP + 4, 24, 52, PLUM)
        pyxel.tri(left, PLAYFIELD_TOP + 56, left + 23, PLAYFIELD_TOP + 56, left + 12, PLAYFIELD_TOP + 66, PLUM)
        pyxel.line(left - 2, PLAYFIELD_TOP + 4, left + 25, PLAYFIELD_TOP + 4, GOLD)
        crown_y = PLAYFIELD_TOP + 22
        pyxel.rect(left + 6, crown_y + 4, 12, 5, GOLD)
        for point in (6, 11, 16):
            pyxel.tri(left + point, crown_y + 4, left + point + 2, crown_y + 4, left + point + 1, crown_y, GOLD)
    pyxel.elli(x - 40, PLAYFIELD_TOP + VIEW_HEIGHT - 18, 80, 24, GOLD)
    for coin in range(8):
        glint = (frame // SWING + coin) % 5 == 0
        pyxel.pset(x - 30 + coin * 9, PLAYFIELD_TOP + VIEW_HEIGHT - 12 + coin % 3, WHITE if glint else ORANGE)
    pyxel.circb(x + 10, PLAYFIELD_TOP + VIEW_HEIGHT - 18, 5, BLUE)


SET_PIECES = (vines, lanterns, frost, gears, hearth, banners)


def draw_set_piece(theme: int, room: int, frame: int) -> None:
    SET_PIECES[theme % len(SET_PIECES)](ANCHORS[room % len(ANCHORS)], frame)
