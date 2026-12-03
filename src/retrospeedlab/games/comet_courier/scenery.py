import pyxel

from retrospeedlab.games.comet_courier.palette import BLACK, CLEAR_KEY
from retrospeedlab.games.comet_courier.sheet import spot
from retrospeedlab.games.comet_courier.stages import ROCK, SOLID, Stage
from retrospeedlab.games.comet_courier.terrain import kind_at
from retrospeedlab.games.comet_courier.themes import Theme
from retrospeedlab.games.comet_courier.tuning import PLAYFIELD_TOP, ROWS, SCREEN_WIDTH, TILE

THEMED = {"#": "Wall", "=": "Girder"}
FIXED = {"X": "Crate", "^": "Spikes", "s": "Spring", "R": "Comet rock"}
SOLID_CHARS = "#X=sR"
WINDOW_EVERY = 3


def walled(stage: Stage, column: int, row: int) -> bool:
    neighbours = ((column - 1, row), (column + 1, row), (column, row - 1), (column, row + 1))
    return all(0 <= x < stage.width and 0 <= y < ROWS and stage.rows[y][x] == "#" for x, y in neighbours)


def tile_name(stage: Stage, column: int, row: int) -> str:
    char = stage.rows[row][column]
    if char == "#" and (row == 0 or stage.rows[row - 1][column] not in SOLID_CHARS):
        return "Rooftop"
    if char == "#" and column % WINDOW_EVERY == 1 and row % 2 == 1 and walled(stage, column, row):
        return "Lit window"
    return THEMED[char] if char in THEMED else FIXED[char]


def visible_tiles(ram: bytes, stage: Stage, camera: int, chars: str) -> list[tuple[int, int, str]]:
    first = camera // TILE
    found: list[tuple[int, int, str]] = []
    for column in range(first, min(stage.width, first + SCREEN_WIDTH // TILE + 2)):
        for row in range(ROWS):
            char = stage.rows[row][column]
            if char not in chars:
                continue
            if char == "R" and kind_at(ram, stage, column, row) != ROCK:
                continue
            found.append((column, row, tile_name(stage, column, row)))
    return found


def blit_tiles(tiles: list[tuple[int, int, str]], camera: int) -> None:
    for column, row, name in tiles:
        placement = spot(name)
        x, y = column * TILE - camera, PLAYFIELD_TOP + row * TILE
        pyxel.blt(x, y, placement.bank, placement.x, placement.y, TILE, TILE, CLEAR_KEY)


def edges(ram: bytes, stage: Stage, tiles: list[tuple[int, int, str]], camera: int) -> None:
    for column, row, name in tiles:
        if name == "Girder":
            continue
        x, y = column * TILE - camera, PLAYFIELD_TOP + row * TILE
        if kind_at(ram, stage, column - 1, row) != SOLID:
            pyxel.line(x, y, x, y + TILE - 1, BLACK)
        if kind_at(ram, stage, column + 1, row) != SOLID:
            pyxel.line(x + TILE - 1, y, x + TILE - 1, y + TILE - 1, BLACK)


def draw_scenery(ram: bytes, stage: Stage, theme: Theme, camera: int) -> None:
    themed = visible_tiles(ram, stage, camera, "#=")
    for source, target in theme.tile_colors():
        pyxel.pal(source, target)
    blit_tiles(themed, camera)
    pyxel.pal()
    edges(ram, stage, themed, camera)
    blit_tiles(visible_tiles(ram, stage, camera, "X^sR"), camera)
