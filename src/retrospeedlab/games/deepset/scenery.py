import pyxel

from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.codes import CRUMBLE, LEDGE, MORTAR, SLAG, SOLIDS, SPIKES, STONE
from retrospeedlab.games.deepset.decor import draw_decor, draw_hero_light, draw_landmark, draw_strata
from retrospeedlab.games.deepset.depths import current_depth
from retrospeedlab.games.deepset.draw import glow, recolor, tile
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.lanterns import lit
from retrospeedlab.games.deepset.layout import DEPTH
from retrospeedlab.games.deepset.palette import BONE, GOLD, NIGHT
from retrospeedlab.games.deepset.terrain import tile_at
from retrospeedlab.games.deepset.themes import THEMES, Theme
from retrospeedlab.games.deepset.tuning import (
    COLUMNS,
    HERO_HEIGHT,
    HERO_WIDTH,
    PLAYFIELD_TOP,
    SCREEN_WIDTH,
    TILE,
    VIEW_HEIGHT,
)

SLAG_SWAP = 16
SHIMMER_EVERY = 48
BLOCK_W, BLOCK_H = 40, 24
PARALLAX = 2
MOTES = 28
MOTE_SALT = (37, 101)
BLOCKS = 12
BLOCK_SALT = (71, 53)
LANTERN_GLOW = 10
LANTERN_PULSE = 20
DRIP_EVERY = 4
DECOR_SHADE = 0.6

Cell = tuple[int, int, int]


def visible_cells(ram: bytes, depth: Depth, camera: int) -> list[Cell]:
    first = camera // TILE
    last = (camera + VIEW_HEIGHT) // TILE + 1
    cells: list[Cell] = []
    for row in range(first, min(depth.rows, last + 1)):
        for column in range(COLUMNS):
            code = tile_at(ram, depth, column, row)
            if code:
                cells.append((code, column, row))
    return cells


def open_at(ram: bytes, depth: Depth, column: int, row: int) -> bool:
    return 0 <= column < COLUMNS and tile_at(ram, depth, column, row) not in SOLIDS


def draw_rock(ram: bytes, depth: Depth, theme: Theme, cells: list[Cell], camera: int) -> None:
    recolor(theme.rock)
    for code, column, row in cells:
        if code != STONE:
            continue
        x, y = column * TILE, PLAYFIELD_TOP + row * TILE - camera
        exposed = any(open_at(ram, depth, column + dx, row + dy) for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)))
        tile(("Rock A" if (column + row) % 2 else "Rock B") if exposed else "Rock deep", x, y)
    pyxel.pal()
    for code, column, row in cells:
        if code != STONE:
            continue
        x, y = column * TILE, PLAYFIELD_TOP + row * TILE - camera
        if open_at(ram, depth, column, row - 1):
            pyxel.line(x, y, x + TILE - 1, y, theme.edge)
        if open_at(ram, depth, column, row + 1):
            pyxel.line(x, y + TILE - 1, x + TILE - 1, y + TILE - 1, NIGHT)
            if (column * 5 + row * 3) % DRIP_EVERY == 0:
                pyxel.line(x + 3, y + TILE, x + 3, y + TILE + 1 + (column + row) % 3, theme.edge)


def draw_hazards(theme: Theme, cells: list[Cell], camera: int, frame: int) -> None:
    recolor(theme.hazard)
    for code, column, row in cells:
        x, y = column * TILE, PLAYFIELD_TOP + row * TILE - camera
        if code == SPIKES:
            tile("Spikes", x, y)
        elif code == SLAG:
            tile("Slag 1" if (frame // SLAG_SWAP + column) % 2 else "Slag 2", x, y)
    pyxel.pal()
    recolor(theme.crumble)
    for code, column, row in cells:
        if code == CRUMBLE:
            tile("Crumble", column * TILE, PLAYFIELD_TOP + row * TILE - camera)
    pyxel.pal()


def draw_fixtures(ram: bytes, depth: Depth, cells: list[Cell], camera: int, frame: int) -> None:
    for code, column, row in cells:
        x, y = column * TILE, PLAYFIELD_TOP + row * TILE - camera
        if code == LEDGE:
            tile("Ledge", x, y)
        elif code == MORTAR:
            tile("Mortar", x, y)
            if (frame + column * 3) % SHIMMER_EVERY < 3:
                pyxel.line(x, y + 1, x + TILE - 1, y + 1, GOLD)
    for index, (lx, ly) in enumerate(depth.lanterns):
        y = PLAYFIELD_TOP + ly - camera
        if -TILE < y < PLAYFIELD_TOP + VIEW_HEIGHT + TILE:
            lamp_lit = lit(ram, index)
            if lamp_lit:
                glow(lx, y, LANTERN_GLOW + frame // LANTERN_PULSE % 2, GOLD, 0.25)
            pyxel.line(lx, y - TILE, lx, y - TILE // 2, BONE if lamp_lit else NIGHT)
            tile("Lantern lit" if lamp_lit else "Lantern dark", lx - TILE // 2, y - TILE // 2)


def draw_backdrop(theme: Theme, camera: int, frame: int) -> None:
    draw_strata(theme, camera)
    shift = camera // PARALLAX
    for index in range(BLOCKS):
        bx = (index * BLOCK_SALT[0]) % (SCREEN_WIDTH - BLOCK_W)
        by = (index * BLOCK_SALT[1] - shift) % (VIEW_HEIGHT + BLOCK_H) - BLOCK_H + PLAYFIELD_TOP
        pyxel.rect(bx, by, BLOCK_W, BLOCK_H, NIGHT)
        pyxel.line(bx, by, bx + BLOCK_W - 1, by, theme.haze)
    for index in range(MOTES):
        speed = 1 + index % 3
        mx = (index * MOTE_SALT[0] + frame // 4) % SCREEN_WIDTH
        my = (index * MOTE_SALT[1] + theme.drift * frame * speed // 3 - camera // speed) % VIEW_HEIGHT
        pyxel.pset(mx, PLAYFIELD_TOP + my, theme.mote if index % 4 else theme.glow)


def draw_depth(ram: bytes, camera: int, frame: int) -> None:
    depth = current_depth(ram)
    theme = THEMES[ram[DEPTH]]
    draw_backdrop(theme, camera, frame)
    draw_decor(ram[DEPTH], camera, frame)
    pyxel.dither(DECOR_SHADE)
    draw_landmark(ram[DEPTH], depth.height, camera, frame)
    pyxel.dither(1.0)
    hero_x, hero_y = hero_pixel(ram)
    draw_hero_light(hero_x + HERO_WIDTH // 2, PLAYFIELD_TOP + hero_y + HERO_HEIGHT // 2 - camera, theme)
    cells = visible_cells(ram, depth, camera)
    draw_rock(ram, depth, theme, cells, camera)
    draw_hazards(theme, cells, camera, frame)
    draw_fixtures(ram, depth, cells, camera, frame)
