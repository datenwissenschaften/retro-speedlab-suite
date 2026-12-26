from dataclasses import replace

import pyxel

from retrospeedlab.games.counterfall.cast import LAB_INK, PROP, blit
from retrospeedlab.games.counterfall.palette import (
    BONE,
    CYAN,
    FOG,
    GOLD,
    GREEN,
    INK,
    LIME,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    RUST,
    SLATE,
    STEEL,
    TEAL,
    VIOLET,
)
from retrospeedlab.games.shared.lab import draw_bricks, draw_gear

GROUND_Y = 168
DAY = (TEAL, CYAN, CYAN, CYAN)
DUSK = (VIOLET, PINK, ORANGE, GOLD)
DAWN = (NIGHT, VIOLET, PINK, ORANGE)
STONE_INK = replace(LAB_INK, brick=STEEL, mortar=SLATE, rust=FOG)
HILLS = ((-40, 116, 170, GREEN), (90, 128, 190, TEAL), (170, 110, 180, GREEN))
CLOUDS = ((30, 30), (150, 22), (230, 44))
MILL_LEFT, MILL_TOP, MILL_RIGHT = 150, 92, 248
ROOF_PEAK = 56
MILL_DOOR_X, MILL_DOOR_Y, MILL_DOOR_WIDTH = 186, 124, 26
WHEEL_X, WHEEL_Y, WHEEL_RADIUS = 104, 118, 42
SPOKES = 8
CHIMES = 4
FLUME_Y = 70
PLANK = 12
BEAM_Y = 64
CROWN_HOME = (198, 92)
CHIPS = ((178, 3), (196, 5), (214, 2), (230, 4))


def sky(bands: tuple[int, ...], bottom: int) -> None:
    height = bottom // len(bands) + 1
    for index, color in enumerate(bands):
        pyxel.rect(0, index * height, pyxel.width, height, color)
        if index:
            pyxel.dither(0.5)
            pyxel.rect(0, index * height - 3, pyxel.width, 3, color)
            pyxel.dither(1.0)


def valley(bands: tuple[int, ...], clock: int) -> None:
    sky(bands, GROUND_Y)
    if bands == DAY:
        pyxel.circ(214, 30, 10, GOLD)
        for x, y in CLOUDS:
            drift = (x + clock // 4) % (pyxel.width + 60) - 30
            pyxel.elli(drift - 16, y, 32, 9, BONE)
            pyxel.elli(drift - 6, y - 5, 18, 9, BONE)
    else:
        pyxel.circ(30, GROUND_Y - 48, 12, GOLD if bands == DUSK else ORANGE)
    for x, top, width, color in HILLS:
        pyxel.elli(x, top, width, 90, color)
    pyxel.rect(0, GROUND_Y, pyxel.width, pyxel.height - GROUND_Y, GREEN)
    pyxel.line(0, GROUND_Y, pyxel.width, GROUND_Y, LIME)
    for x in range(4, pyxel.width, 14):
        pyxel.line(x, GROUND_Y + 2 + x % 3, x + 2, GROUND_Y - 1 + x % 3, LIME)


def far_mill(x: int, y: int, shut: bool) -> None:
    pyxel.rect(x, y, 18, 14, FOG)
    pyxel.tri(x - 3, y, x + 21, y, x + 9, y - 9, RUST)
    pyxel.rect(x + 6, y + 6, 6, 8, RUST if shut else NIGHT)
    if shut:
        pyxel.line(x + 6, y + 9, x + 11, y + 9, NIGHT)
    pyxel.circb(x - 3, y + 8, 6, RUST)
    pyxel.line(x - 9, y + 8, x + 3, y + 8, RUST)
    pyxel.line(x - 3, y + 2, x - 3, y + 14, RUST)


def mill_front(door_open: bool, clock: int) -> None:
    draw_bricks(STONE_INK, MILL_LEFT, MILL_TOP, MILL_RIGHT, GROUND_Y)
    pyxel.tri(MILL_LEFT - 8, MILL_TOP, MILL_RIGHT + 8, MILL_TOP, (MILL_LEFT + MILL_RIGHT) // 2, ROOF_PEAK, RUST)
    pyxel.trib(MILL_LEFT - 8, MILL_TOP, MILL_RIGHT + 8, MILL_TOP, (MILL_LEFT + MILL_RIGHT) // 2, ROOF_PEAK, NIGHT)
    pyxel.rect(MILL_LEFT - 8, MILL_TOP, MILL_RIGHT - MILL_LEFT + 16, 3, NIGHT)
    pyxel.rect(MILL_RIGHT - 30, MILL_TOP + 10, 14, 12, GOLD if door_open else NIGHT)
    pyxel.rectb(MILL_RIGHT - 31, MILL_TOP + 9, 16, 14, RUST)
    height = GROUND_Y - MILL_DOOR_Y
    pyxel.rect(MILL_DOOR_X - 3, MILL_DOOR_Y - 3, MILL_DOOR_WIDTH + 6, height + 3, RUST)
    if not door_open:
        pyxel.rect(MILL_DOOR_X, MILL_DOOR_Y, MILL_DOOR_WIDTH, height, ORANGE)
        for plank in range(MILL_DOOR_X + 6, MILL_DOOR_X + MILL_DOOR_WIDTH, 7):
            pyxel.line(plank, MILL_DOOR_Y + 1, plank, GROUND_Y - 1, RUST)
        return
    pyxel.rect(MILL_DOOR_X, MILL_DOOR_Y, MILL_DOOR_WIDTH, height, GOLD)
    right = MILL_DOOR_X + MILL_DOOR_WIDTH
    pyxel.dither(0.35 + 0.1 * (clock // 12 % 2))
    pyxel.tri(MILL_DOOR_X, GROUND_Y, right, GROUND_Y, MILL_DOOR_X - 8, GROUND_Y + 8, GOLD)
    pyxel.tri(right, GROUND_Y, MILL_DOOR_X - 8, GROUND_Y + 8, right + 8, GROUND_Y + 8, GOLD)
    pyxel.dither(1.0)


def wheel(angle: float, swing: int, clock: int) -> None:
    for ring in (WHEEL_RADIUS, WHEEL_RADIUS - 1, WHEEL_RADIUS - 6):
        pyxel.circb(WHEEL_X, WHEEL_Y, ring, RUST)
    for spoke in range(SPOKES):
        turn = angle + spoke * 360 / SPOKES
        tip_x, tip_y = WHEEL_X + pyxel.cos(turn) * WHEEL_RADIUS, WHEEL_Y + pyxel.sin(turn) * WHEEL_RADIUS
        pyxel.line(WHEEL_X, WHEEL_Y, tip_x, tip_y, RUST)
        pyxel.rect(tip_x - 2, tip_y - 2, 5, 5, ORANGE)
    pyxel.circ(WHEEL_X, WHEEL_Y, 6, GOLD)
    pyxel.circb(WHEEL_X, WHEEL_Y, 6, RUST)
    for chime in range(CHIMES):
        turn = angle + chime * 360 / CHIMES + 22
        x = WHEEL_X + pyxel.cos(turn) * (WHEEL_RADIUS - 14)
        y = WHEEL_Y + pyxel.sin(turn) * (WHEEL_RADIUS - 14)
        sway = round(pyxel.sin(clock * 9 + chime * 90) * swing)
        pyxel.line(x, y, x + sway, y + 6, GOLD)
        blit("Bell", round(x) + sway, round(y) + 14, False, PROP)


def flume(flowing: bool, clock: int) -> None:
    pyxel.rect(0, FLUME_Y, WHEEL_X - 4, 6, RUST)
    pyxel.line(0, FLUME_Y, WHEEL_X - 5, FLUME_Y, ORANGE)
    for post in range(10, WHEEL_X - 10, 30):
        pyxel.rect(post, FLUME_Y + 6, 3, GROUND_Y - FLUME_Y - 6, RUST)
    if not flowing:
        return
    for x in range(0, WHEEL_X - 4, 6):
        pyxel.pset(x + clock % 6, FLUME_Y + 2, BONE)
    pour = WHEEL_Y - WHEEL_RADIUS - FLUME_Y + 4
    pyxel.rect(WHEEL_X - 6, FLUME_Y + 2, 5, pour, CYAN)
    for drop in range(5):
        spray = (clock * 2 + drop * 7) % 12
        pyxel.pset(WHEEL_X - 8 + drop * 3 + spray // 3 * (drop - 2), FLUME_Y + pour - spray // 2, BONE)


def stream(clock: int) -> None:
    pyxel.rect(0, GROUND_Y + 4, pyxel.width, 10, TEAL)
    for x in range(-(clock // 2) % 20, pyxel.width, 20):
        pyxel.line(x, GROUND_Y + 8, x + 7, GROUND_Y + 8, CYAN)


def wheel_yard(bands: tuple[int, ...], angle: float, swing: int, flowing: bool, clock: int) -> None:
    valley(bands, clock)
    mill_front(bands != DAWN, clock)
    stream(clock)
    flume(flowing, clock)
    wheel(angle, swing, clock)


def planks(top: int, bottom: int) -> None:
    pyxel.rect(0, top, pyxel.width, bottom - top, RUST)
    for x in range(0, pyxel.width, PLANK):
        pyxel.line(x, top, x, bottom - 1, NIGHT)
        if x % 36 == 0:
            pyxel.pset(x + 4, top + 6, ORANGE)


def mill_room(window_bands: tuple[int, ...]) -> None:
    pyxel.cls(INK)
    planks(0, GROUND_Y)
    pyxel.rect(18, 40, 44, 46, RUST)
    for index, color in enumerate(window_bands):
        pyxel.rect(22, 44 + index * 10, 36, 10, color)
    pyxel.rect(39, 44, 2, 38, RUST)
    pyxel.rect(0, BEAM_Y - 34, pyxel.width, 6, NIGHT)
    pyxel.line(0, BEAM_Y - 34, pyxel.width, BEAM_Y - 34, ORANGE)
    pyxel.rect(0, GROUND_Y, pyxel.width, pyxel.height - GROUND_Y, SLATE)
    pyxel.line(0, GROUND_Y, pyxel.width, GROUND_Y, FOG)
    for x in range(8, pyxel.width, 24):
        pyxel.line(x, GROUND_Y + 1, x - 6, pyxel.height, NIGHT)


def gears(spin: float, crown: tuple[int, int] | None) -> None:
    pyxel.rect(CROWN_HOME[0] - 2, BEAM_Y - 28, 4, CROWN_HOME[1] - BEAM_Y + 28, STEEL)
    draw_gear(160, 104, 16, -spin * 1.6, LAB_INK)
    draw_gear(122, 88, 10, spin * 2.6, LAB_INK)
    if crown is not None:
        draw_gear(*crown, 26, spin, LAB_INK)
        return
    pyxel.dither(0.4)
    pyxel.circb(*CROWN_HOME, 26, FOG)
    pyxel.circb(*CROWN_HOME, 29, FOG)
    pyxel.dither(1.0)
    pyxel.circ(*CROWN_HOME, 4, STEEL)
    for x, size in CHIPS:
        pyxel.rect(x, GROUND_Y - 2 - size % 2, 2 + size % 3, 2, GOLD)


def maw(x: int, y: int, size: int, gape: int, eye: int) -> None:
    for tooth in range(12):
        angle = tooth * 30 + gape * 4
        pyxel.circ(x + 15 * size * pyxel.cos(angle), y + 13 * size * pyxel.sin(angle), 3 * size, RUST)
    pyxel.elli(x - 19 * size, y - 12 * size, 38 * size, 24 * size, SLATE)
    pyxel.ellib(x - 19 * size, y - 12 * size, 38 * size, 24 * size, FOG)
    for offset in range(-12, 13, 6):
        tip, mid = x + offset * size, y - gape
        pyxel.tri(tip - 3 * size, mid - 2 * size, tip + 3 * size, mid - 2 * size, tip, mid + 3 * size, BONE)
        low = y + gape
        pyxel.tri(tip - 3 * size, low + 2 * size, tip + 3 * size, low + 2 * size, tip, low - 3 * size, BONE)
    pyxel.circ(x, y - 9 * size, 4 * size, BONE)
    if eye == NIGHT:
        pyxel.rect(x - 4 * size, y - 9 * size, 8 * size + 1, size + 1, NIGHT)
    else:
        pyxel.circ(x, y - 9 * size, 2 * size, eye)
    pyxel.circb(x, y - 9 * size, 4 * size, NIGHT)


def sparks(x: int, y: int, since: int) -> None:
    if not 0 <= since < 16:
        return
    for spark in range(8):
        angle = spark * 45 + 20
        reach = since * 2 + spark % 3 * 2
        color = (GOLD, ORANGE, RED)[spark % 3]
        pyxel.rect(x + pyxel.cos(angle) * reach, y + pyxel.sin(angle) * reach, 2, 2, color)
