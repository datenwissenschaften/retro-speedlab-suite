import pyxel

from retrospeedlab.games.hailward.crown import crown_x, exposed, heart_spot
from retrospeedlab.games.hailward.draw import glow
from retrospeedlab.games.hailward.layout import CROWN_FLASH, CROWN_GROW, HEART, ICICLE_HEALTH
from retrospeedlab.games.hailward.palette import FOAM, GULL, ICE, INK, LAMP, MIST, SLATE, STORM
from retrospeedlab.games.hailward.tuning import (
    CROWN_Y,
    GROW_FRAMES,
    HEART_HP,
    HEART_RADIUS,
    ICICLE_HP,
    ICICLE_LENGTHS,
    ICICLE_OFFSETS,
    ICICLES,
)
from retrospeedlab.games.shared.ram import Memory, word

BODY = ((-44, 2, 14), (-26, -6, 18), (0, -10, 22), (26, -6, 18), (44, 2, 14), (-12, 4, 16), (14, 4, 16))
SPIKES = (-30, -15, 0, 15, 30)
SPIKE_HEIGHTS = (10, 14, 20, 14, 10)
ICICLE_TOP = CROWN_Y + 10


def draw_body(x: int, clock: int) -> None:
    sway = clock // 20 % 2
    glow(x, CROWN_Y, 64, ICE, 0.12)
    for dx, dy, radius in BODY:
        pyxel.circ(x + dx, CROWN_Y + dy - 3, radius, MIST)
    for dx, dy, radius in BODY:
        pyxel.circ(x + dx, CROWN_Y + dy + sway, radius - 1, SLATE)
    for dx, dy, radius in BODY:
        pyxel.circ(x + dx, CROWN_Y + dy + sway + 4, radius - 4, STORM)
    for dx, height in zip(SPIKES, SPIKE_HEIGHTS):
        top = CROWN_Y - 22 - height
        pyxel.tri(x + dx - 4, CROWN_Y - 20, x + dx + 4, CROWN_Y - 20, x + dx, top, ICE)
        pyxel.line(x + dx, top, x + dx + 4, CROWN_Y - 20, FOAM)
    pyxel.rect(x - 34, CROWN_Y - 22, 69, 4, MIST)
    pyxel.line(x - 34, CROWN_Y - 22, x + 34, CROWN_Y - 22, FOAM)


def draw_eyes(x: int, clock: int, angry: bool) -> None:
    blink = clock % 150 < 6
    for side in (-1, 1):
        ex = x + side * 12
        if blink:
            pyxel.line(ex - 3, CROWN_Y - 6, ex + 3, CROWN_Y - 6, ICE)
            continue
        pyxel.rect(ex - 3, CROWN_Y - 8, 7, 4, ICE)
        pyxel.rect(ex - 1 + side, CROWN_Y - 7, 2, 2, INK)
        if angry:
            pyxel.line(ex - 4 * side, CROWN_Y - 11, ex + 4 * side, CROWN_Y - 9, INK)


def draw_icicles(ram: Memory, x: int) -> None:
    grown = (GROW_FRAMES - ram[CROWN_GROW]) / GROW_FRAMES
    for index in range(ICICLES):
        health = ram[ICICLE_HEALTH + index]
        if not health:
            continue
        length = max(3, int(ICICLE_LENGTHS[index] * (0.35 + 0.65 * health / ICICLE_HP) * grown))
        ix = x + ICICLE_OFFSETS[index]
        pyxel.tri(ix - 4, ICICLE_TOP, ix + 4, ICICLE_TOP, ix, ICICLE_TOP + length, ICE)
        pyxel.line(ix - 3, ICICLE_TOP, ix, ICICLE_TOP + length, FOAM)
        pyxel.line(ix + 4, ICICLE_TOP, ix, ICICLE_TOP + length, GULL)


def draw_heart(ram: Memory, clock: int) -> None:
    x, y = heart_spot(ram)
    if not exposed(ram):
        pyxel.circ(x, y, HEART_RADIUS, GULL)
        pyxel.circb(x, y, HEART_RADIUS, MIST)
        return
    pulse = clock // 8 % 2
    glow(x, y, HEART_RADIUS + 6 + pulse, ICE, 0.35)
    hot = ram[CROWN_FLASH] and clock % 4 < 2
    pyxel.circ(x, y, HEART_RADIUS, LAMP if hot else ICE)
    pyxel.circ(x - 2, y - 2, 3, FOAM)
    inner = HEART_RADIUS * word(ram, HEART) // HEART_HP
    pyxel.circb(x, y, max(1, inner), INK)


def draw_crown(ram: Memory, clock: int) -> None:
    x = crown_x(ram)
    draw_body(x, clock)
    draw_icicles(ram, x)
    draw_heart(ram, clock)
    draw_eyes(x, clock, exposed(ram))
