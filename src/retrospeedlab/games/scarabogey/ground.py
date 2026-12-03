from collections.abc import Callable
from functools import cache

import pyxel

from retrospeedlab.games.scarabogey.codes import BED, CUP, GRASS, HEDGE, SAND, SLOPES, SOLID, TEE, WALL, WATER
from retrospeedlab.games.scarabogey.gardenart import LANDMARK_TILES, landmark, ornament
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.palette import BARK, CREAM, INK, LEAF, LIME, MOSS, NIGHT, SKY, STONE
from retrospeedlab.games.scarabogey.palette import SAND as SAND_COLOR
from retrospeedlab.games.scarabogey.palette import WATER as WATER_COLOR
from retrospeedlab.games.scarabogey.themes import THEMES, Theme
from retrospeedlab.games.scarabogey.tuning import COLUMNS, TILE

STRIPE_ROWS = 2
ORNAMENT_CHANCE = 10
AROUND = ((1, 0), (-1, 0), (0, 1), (0, -1))
Painter = Callable[[pyxel.Image, Hole, Theme, int, int], None]


def scatter(column: int, row: int, salt: int) -> int:
    return (column * 73 + row * 151 + salt * 29) * 2654435761 >> 7 & 0xFF


def lawn_color(theme: Theme, row: int) -> int:
    return theme.lawn if row // STRIPE_ROWS % 2 == 0 else theme.stripe


def paint_lawn(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, lawn_color(theme, row))
    if scatter(column, row, 1) < 40:
        image.pset(x + scatter(column, row, 2) % TILE, y + scatter(column, row, 3) % TILE, theme.stripe)


def paint_edge(image: pyxel.Image, hole: Hole, column: int, row: int, color: int) -> None:
    x, y = column * TILE, row * TILE
    if hole.kind(column, row - 1) not in SOLID:
        image.line(x, y, x + TILE - 1, y, color)
    if hole.kind(column - 1, row) not in SOLID:
        image.line(x, y, x, y + TILE - 1, color)
    if hole.kind(column + 1, row) not in SOLID:
        image.line(x + TILE - 1, y, x + TILE - 1, y + TILE - 1, INK)
    if hole.kind(column, row + 1) not in SOLID:
        image.line(x, y + TILE - 1, x + TILE - 1, y + TILE - 1, INK)


def deep(hole: Hole, column: int, row: int) -> bool:
    return hole.kind(column, row) in SOLID and all(hole.kind(column + dx, row + dy) in SOLID for dx, dy in AROUND)


def paint_wall(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    if deep(hole, column, row):
        image.rect(x, y, TILE, TILE, theme.ground)
        if scatter(column, row, 4) < 60:
            image.pset(x + scatter(column, row, 5) % TILE, y + scatter(column, row, 6) % TILE, theme.speck)
        if scatter(column, row, 30) < ORNAMENT_CHANCE:
            ornament(image, hole.theme, column, row, scatter(column, row, 31))
        return
    image.rect(x, y, TILE, TILE, STONE)
    image.rect(x + 1, y + 1, TILE - 2, TILE - 3, NIGHT if scatter(column, row, 7) < 128 else STONE)
    image.line(x + 1, y + 1, x + TILE - 2, y + 1, CREAM)
    paint_edge(image, hole, column, row, CREAM)


def paint_bed(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, theme.bed)
    for salt in range(2):
        if scatter(column, row, 8 + salt) < 150:
            fx, fy = x + 1 + scatter(column, row, 10 + salt) % 5, y + 1 + scatter(column, row, 12 + salt) % 5
            image.pset(fx, fy, theme.blooms[salt])
            image.pset(fx + 1, fy, LEAF)
    paint_edge(image, hole, column, row, theme.speck)


def paint_hedge(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, MOSS)
    image.rect(x + 1, y + 1, TILE - 2, TILE - 2, LEAF)
    for spot in range(3):
        image.pset(x + 1 + scatter(column, row, 14 + spot) % 6, y + 1 + scatter(column, row, 17 + spot) % 6, LIME)
    image.pset(x + 2, y + 5, MOSS)


def paint_water(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, WATER_COLOR)
    if hole.kind(column, row - 1) != WATER:
        image.line(x, y, x + TILE - 1, y, SKY)
    if scatter(column, row, 20) < 70:
        image.pset(x + 2, y + 3, SKY)


def paint_sand(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, SAND_COLOR)
    for salt in range(3):
        image.pset(x + scatter(column, row, 21 + salt) % TILE, y + scatter(column, row, 24 + salt) % TILE, BARK)


def paint_slope(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    x, y = column * TILE, row * TILE
    image.rect(x, y, TILE, TILE, theme.stripe)
    image.dither(0.5)
    image.rect(x, y, TILE, TILE, theme.lawn)
    image.dither(1.0)


def paint_tee(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    paint_lawn(image, hole, theme, column, row)
    x, y = column * TILE, row * TILE
    image.rectb(x, y, TILE, TILE, CREAM)
    image.pset(x + 1, y + 1, SAND_COLOR)
    image.pset(x + TILE - 2, y + TILE - 2, SAND_COLOR)


def paint_cup(image: pyxel.Image, hole: Hole, theme: Theme, column: int, row: int) -> None:
    paint_lawn(image, hole, theme, column, row)
    x, y = column * TILE + TILE // 2, row * TILE + TILE // 2
    image.circ(x, y, 4, LIME)
    image.circ(x, y, 3, INK)
    image.line(x - 2, y + 2, x + 2, y + 2, NIGHT)


PAINTERS: dict[int, Painter] = {
    GRASS: paint_lawn,
    WALL: paint_wall,
    BED: paint_bed,
    HEDGE: paint_hedge,
    WATER: paint_water,
    SAND: paint_sand,
    TEE: paint_tee,
    CUP: paint_cup,
    **{slope: paint_slope for slope in SLOPES},
}


@cache
def ground_image(hole: Hole) -> pyxel.Image:
    image = pyxel.Image(COLUMNS * TILE, hole.rows * TILE)
    theme = THEMES[hole.theme]
    for row in range(hole.rows):
        for column in range(COLUMNS):
            PAINTERS[hole.kind(column, row)](image, hole, theme, column, row)
    spot = landmark_spot(hole)
    if spot is not None:
        landmark(image, hole.theme, *spot)
    return image


def landmark_spot(hole: Hole) -> tuple[int, int] | None:
    span = range(LANDMARK_TILES)
    spots = [
        (column, row)
        for row in range(1, hole.rows - LANDMARK_TILES)
        for column in range(1, COLUMNS - LANDMARK_TILES)
        if all(deep(hole, column + dx, row + dy) for dx in span for dy in span)
    ]
    tee_column, tee_row = hole.tee
    return min(spots, key=lambda spot: abs(spot[0] - tee_column) + abs(spot[1] - tee_row), default=None)
