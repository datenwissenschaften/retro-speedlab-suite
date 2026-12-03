from collections.abc import Callable

import pyxel

from retrospeedlab.games.counterfall.codes import EMPTY, WALL
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.palette import BONE, GOLD, NIGHT, RUST, SLATE, STEEL
from retrospeedlab.games.counterfall.themes import Theme
from retrospeedlab.games.counterfall.tuning import COLUMNS, TILE

Prop = Callable[[int, int, Theme, int], None]
FLOOR_EVERY = 6
CEILING_EVERY = 8
SALT = 2654435761
FLICKER = 12


def spread(cell: int) -> int:
    return cell * SALT >> 9 & 0xFF


def barrel(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.rect(x + 3, y + 4, 10, 12, STEEL)
    pyxel.line(x + 3, y + 7, x + 12, y + 7, theme.glow)
    pyxel.line(x + 3, y + 12, x + 12, y + 12, theme.glow)
    pyxel.line(x + 4, y + 5, x + 4, y + 15, STEEL)


def crates(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.rect(x + 1, y + 8, 14, 8, STEEL)
    pyxel.rectb(x + 1, y + 8, 14, 8, RUST)
    pyxel.line(x + 1, y + 8, x + 14, y + 15, RUST)
    pyxel.rect(x + 4, y + 2, 8, 6, STEEL)
    pyxel.rectb(x + 4, y + 2, 8, 6, RUST)


def sacks(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.elli(x + 1, y + 9, 9, 7, STEEL)
    pyxel.elli(x + 7, y + 10, 8, 6, STEEL)
    pyxel.line(x + 4, y + 9, x + 6, y + 9, theme.glow)


def cog_pile(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.circ(x + 6, y + 11, 5, STEEL)
    pyxel.circ(x + 6, y + 11, 2, NIGHT)
    pyxel.circb(x + 12, y + 13, 3, theme.glow)


def lantern(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.rect(x + 5, y + 8, 6, 8, STEEL)
    pyxel.rect(x + 6, y + 9, 4, 5, GOLD if (frame // FLICKER + x) % 3 else theme.glow)
    pyxel.line(x + 5, y + 7, x + 10, y + 7, STEEL)


def banner_stand(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.line(x + 3, y + 1, x + 3, y + 15, STEEL)
    pyxel.rect(x + 4, y + 2, 8, 8, theme.glow)
    pyxel.tri(x + 4, y + 10, x + 11, y + 10, x + 8, y + 13, theme.glow)
    pyxel.pset(x + 8, y + 5, GOLD)


def hanging_lamp(x: int, y: int, theme: Theme, frame: int) -> None:
    pyxel.line(x + 8, y, x + 8, y + 6, STEEL)
    pyxel.tri(x + 4, y + 9, x + 12, y + 9, x + 8, y + 5, SLATE)
    pyxel.pset(x + 8, y + 10, GOLD if (frame // FLICKER + x) % 4 else BONE)


def hook(x: int, y: int, theme: Theme, frame: int) -> None:
    for link in range(0, 8, 3):
        pyxel.rectb(x + 7, y + link, 2, 3, STEEL)
    pyxel.line(x + 8, y + 9, x + 8, y + 12, SLATE)
    pyxel.line(x + 8, y + 12, x + 11, y + 10, SLATE)


FLOOR_PROPS: tuple[Prop, ...] = (barrel, crates, sacks, cog_pile, lantern, banner_stand)
CEILING_PROPS: tuple[Prop, ...] = (hook, hanging_lamp, hook, hanging_lamp, hanging_lamp, hanging_lamp)


def clear(tiles: tuple[int, ...], cell: int) -> bool:
    return 0 <= cell < len(tiles) and tiles[cell] == EMPTY


def draw_props(room: Room, area: int, theme: Theme, top: int, frame: int) -> None:
    tiles = room.tiles
    for cell, code in enumerate(tiles):
        column = cell % COLUMNS
        if code != EMPTY or not 0 < column < COLUMNS - 1:
            continue
        x, y = column * TILE - TILE // 2, top + cell // COLUMNS * TILE
        roomy = clear(tiles, cell - 1) and clear(tiles, cell + 1)
        below = cell + COLUMNS < len(tiles) and tiles[cell + COLUMNS] == WALL
        above = cell >= COLUMNS and tiles[cell - COLUMNS] == WALL
        if below and roomy and clear(tiles, cell - COLUMNS) and spread(cell) % FLOOR_EVERY == 0:
            FLOOR_PROPS[area % len(FLOOR_PROPS)](x, y - TILE, theme, frame)
        elif above and roomy and clear(tiles, cell + COLUMNS) and spread(cell) % CEILING_EVERY == 0:
            CEILING_PROPS[area % len(CEILING_PROPS)](x, y, theme, frame)
