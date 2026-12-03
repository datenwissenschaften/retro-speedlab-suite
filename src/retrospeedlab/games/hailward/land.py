from dataclasses import dataclass

import pyxel

from retrospeedlab.games.hailward.coasts import Coast
from retrospeedlab.games.hailward.draw import glow, sprite
from retrospeedlab.games.hailward.palette import AMBER, FOAM, GULL, INK, LAMP, MIST, RUST, SLATE, STORM, TIMBER
from retrospeedlab.games.hailward.sky import profile_y
from retrospeedlab.games.hailward.tuning import LANTERN_X, SCREEN_HEIGHT
from retrospeedlab.games.hailward.village import WINDOWS

GROUND = (
    (0, 181),
    (10, 180),
    (24, 174),
    (30, 168),
    (58, 168),
    (64, 180),
    (78, 184),
    (96, 191),
    (104, 198),
    (110, 206),
    (112, 240),
)
CLIFF_RIGHT = 112
TOWER_TOP, TOWER_BASE = 93, 168
TOP_HALF, BASE_HALF = 6, 10
BANDS = ((112, 122), (140, 150))
GALLERY_Y = 90
LANTERN_TOP, LANTERN_BOTTOM = 76, 90
DOME_TOP = 67
QUAY = (96, 198, 24, 5)
WINDOW_SIZE = (3, 4)


@dataclass(slots=True, frozen=True)
class House:
    left: int
    top: int
    width: int
    height: int
    peak: int


HOUSES = (
    House(2, 166, 20, 14, 157),
    House(60, 168, 18, 13, 160),
    House(80, 178, 15, 12, 171),
    House(14, 184, 22, 14, 176),
)


def draw_ground(coast: Coast) -> None:
    for x in range(CLIFF_RIGHT + 1):
        top = profile_y(GROUND, x)
        pyxel.line(x, top, x, SCREEN_HEIGHT, coast.soil)
        pyxel.line(x, top, x, top + 1, coast.grass)
        if x % 7 == 0:
            pyxel.line(x, top + 6, x + 3, top + 9, coast.strata)
        for depth in range(14, 72, 11):
            if (x * 7 + depth * 3) % 23 < 3:
                pyxel.rect(x, top + depth + x % 5, 3, 2, coast.strata)
    left, top, width, height = QUAY
    pyxel.rect(left, top, width, height, SLATE)
    pyxel.line(left, top, left + width - 1, top, GULL)
    for post in range(left + 3, left + width, 7):
        pyxel.rect(post, top - 2, 2, 2, INK)


def draw_house(house: House, coast: Coast) -> None:
    pyxel.rect(house.left, house.top, house.width, house.height, coast.wall)
    pyxel.line(house.left + house.width - 1, house.top, house.left + house.width - 1, house.top + house.height, SLATE)
    right = house.left + house.width
    pyxel.tri(house.left - 2, house.top, right + 1, house.top, house.left + house.width // 2, house.peak, coast.roof)
    pyxel.line(house.left - 2, house.top, house.left + house.width // 2, house.peak, INK)
    pyxel.rect(house.left + house.width - 6, house.peak + 2, 3, house.top - house.peak - 1, STORM)


def draw_windows(mask: int, flash: int) -> None:
    for index, (x, y) in enumerate(WINDOWS):
        lit = mask >> index & 1
        if lit:
            glow(x + 1, y + 2, 5, AMBER, 0.2)
        pyxel.rect(x, y, *WINDOW_SIZE, (LAMP if flash % 4 > 1 else AMBER) if lit else INK)
        pyxel.pset(x + 1, y + 1, AMBER if lit else STORM)


def draw_village(coast: Coast, mask: int, flash: int) -> None:
    for house in HOUSES:
        draw_house(house, coast)
    draw_windows(mask, flash)


def tower_half(y: int) -> int:
    return TOP_HALF + (BASE_HALF - TOP_HALF) * (y - TOWER_TOP) // (TOWER_BASE - TOWER_TOP)


def draw_tower() -> None:
    for y in range(TOWER_TOP, TOWER_BASE):
        half = tower_half(y)
        banded = any(top <= y < bottom for top, bottom in BANDS)
        pyxel.line(LANTERN_X - half, y, LANTERN_X + half, y, RUST if banded else FOAM)
        pyxel.line(LANTERN_X + half - 2, y, LANTERN_X + half, y, TIMBER if banded else MIST)
    pyxel.rect(LANTERN_X - 2, TOWER_BASE - 9, 4, 9, TIMBER)
    pyxel.rect(LANTERN_X - 1, 128, 2, 4, AMBER)


def draw_lantern(lit: bool) -> None:
    pyxel.rect(LANTERN_X - 11, GALLERY_Y, 22, 3, INK)
    for post in range(LANTERN_X - 10, LANTERN_X + 11, 4):
        pyxel.line(post, GALLERY_Y - 4, post, GALLERY_Y, INK)
    pyxel.line(LANTERN_X - 10, GALLERY_Y - 4, LANTERN_X + 10, GALLERY_Y - 4, INK)
    pyxel.rect(LANTERN_X - 6, LANTERN_TOP, 13, LANTERN_BOTTOM - LANTERN_TOP, INK)
    pyxel.rect(LANTERN_X - 5, LANTERN_TOP + 1, 11, LANTERN_BOTTOM - LANTERN_TOP - 2, LAMP if lit else AMBER)
    pyxel.line(LANTERN_X - 2, LANTERN_TOP + 1, LANTERN_X - 2, LANTERN_BOTTOM - 2, AMBER)
    pyxel.line(LANTERN_X + 2, LANTERN_TOP + 1, LANTERN_X + 2, LANTERN_BOTTOM - 2, AMBER)
    pyxel.tri(LANTERN_X - 8, LANTERN_TOP, LANTERN_X + 8, LANTERN_TOP, LANTERN_X, DOME_TOP, RUST)
    pyxel.pset(LANTERN_X, DOME_TOP - 1, AMBER)
    sprite("Keeper", LANTERN_X + 9, GALLERY_Y - 8)


def draw_lighthouse(lit: bool) -> None:
    draw_tower()
    draw_lantern(lit)
