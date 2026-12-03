from functools import cache

import pyxel

from retrospeedlab.games.scarabogey.codes import BED, CUP, GRASS, HEDGE, SAND, SLOPES, TEE, WALL, WATER
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.palette import CREAM, LEAF, RED
from retrospeedlab.games.scarabogey.palette import SAND as SAND_COLOR
from retrospeedlab.games.scarabogey.palette import WATER as WATER_COLOR
from retrospeedlab.games.scarabogey.themes import THEMES
from retrospeedlab.games.scarabogey.tuning import COLUMNS

THUMB_SCALE = 2


def tile_color(hole: Hole, kind: int) -> int:
    theme = THEMES[hole.theme]
    colors = {
        GRASS: theme.lawn,
        WALL: theme.ground,
        BED: theme.bed,
        HEDGE: LEAF,
        WATER: WATER_COLOR,
        SAND: SAND_COLOR,
        TEE: CREAM,
        CUP: RED,
    }
    return theme.stripe if kind in SLOPES else colors[kind]


@cache
def thumb_image(hole: Hole) -> pyxel.Image:
    image = pyxel.Image(COLUMNS * THUMB_SCALE, hole.rows * THUMB_SCALE)
    for row in range(hole.rows):
        for column in range(COLUMNS):
            color = tile_color(hole, hole.kind(column, row))
            image.rect(column * THUMB_SCALE, row * THUMB_SCALE, THUMB_SCALE, THUMB_SCALE, color)
    return image


def draw_thumb(hole: Hole, x: int, y: int, top: int, height: int) -> None:
    pyxel.blt(x, y, thumb_image(hole), 0, top, COLUMNS * THUMB_SCALE, height)
