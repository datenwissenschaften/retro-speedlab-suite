import pyxel

from retrospeedlab.games.sumspire.draw import sprite, tinted
from retrospeedlab.games.sumspire.floors import CRUMBLE, EMPTY, LEDGE, SOLID, SPIKE, SPRING, Floor
from retrospeedlab.games.sumspire.layout import DOOR_OPEN, FRAME
from retrospeedlab.games.sumspire.layout import FLOOR as ROOM
from retrospeedlab.games.sumspire.palette import BLUE, DUSK, NIGHT, ORANGE, STONE, WHITE
from retrospeedlab.games.sumspire.setpieces import draw_set_piece
from retrospeedlab.games.sumspire.terrain import kind_at
from retrospeedlab.games.sumspire.themes import THEMES, Theme
from retrospeedlab.games.sumspire.tuning import COLUMNS, PLAYFIELD_TOP, ROWS, SCREEN_WIDTH, TILE, VIEW_HEIGHT

TILE_SPRITES = {SOLID: "Block", CRUMBLE: "Crumbling block", LEDGE: "Ledge", SPIKE: "Spikes", SPRING: "Spring pad"}
THEMED = frozenset({SOLID, CRUMBLE, LEDGE})
WINDOW_COLUMNS = (4, 11)
WINDOW_ROW = 1
LAMP_SPOTS = ((2, 4), (13, 4), (7, 7), (3, 9), (12, 9))
LAMP_FLICKER = 8
GLOW_RADIUS = 4


def window_free(floor: Floor, column: int) -> bool:
    return all(floor.kinds[row * COLUMNS + column] == EMPTY for row in (WINDOW_ROW, WINDOW_ROW + 1))


def lamp_spot(floor: Floor, column: int, row: int) -> bool:
    return all(floor.kinds[around * COLUMNS + column] == EMPTY for around in (row - 1, row, row + 1))


def draw_backdrop(floor: Floor, theme: Theme, frame: int) -> None:
    pyxel.rect(0, PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT, theme.back_dark)
    swapped((*theme.backdrop_swaps(), (DUSK, theme.back_dark)))
    for row in range(ROWS):
        for column in range(COLUMNS):
            sprite("Backdrop", column * TILE, PLAYFIELD_TOP + row * TILE, False)
    pyxel.pal()
    for column in WINDOW_COLUMNS:
        if window_free(floor, column):
            swaps = ((STONE, theme.back_mid), (BLUE, theme.sky))
            tinted("Window", column * TILE, PLAYFIELD_TOP + WINDOW_ROW * TILE, False, swaps)
    for column, row in LAMP_SPOTS:
        if lamp_spot(floor, column, row):
            lamp(column * TILE + TILE // 2, PLAYFIELD_TOP + row * TILE + TILE // 2, theme, frame + column * 13)


def lamp(x: int, y: int, theme: Theme, frame: int) -> None:
    flicker = frame // LAMP_FLICKER % 3
    pyxel.circ(x, y - 2, GLOW_RADIUS + (flicker == 0), theme.back_mid)
    pyxel.rect(x - 3, y + 3, 7, 2, NIGHT)
    pyxel.line(x, y + 2, x, y + 5, NIGHT)
    pyxel.tri(x - 2, y + 2, x + 2, y + 2, x + flicker - 1, y - 4, ORANGE)
    pyxel.tri(x - 1, y + 2, x + 1, y + 2, x, y - 2 + (flicker == 1), theme.glow)
    pyxel.pset(x, y + 1, WHITE)


def draw_tiles(ram: bytes, floor: Floor, theme: Theme, themed: bool) -> None:
    for row in range(ROWS):
        for column in range(COLUMNS):
            kind = kind_at(ram, floor, column, row)
            if kind in TILE_SPRITES and (kind in THEMED) == themed:
                sprite(TILE_SPRITES[kind], column * TILE, PLAYFIELD_TOP + row * TILE, False)


def swapped(swaps: tuple[tuple[int, int], ...]) -> None:
    for source, target in swaps:
        pyxel.pal(source, target)


def draw_door(ram: bytes, floor: Floor) -> None:
    if floor.door is None:
        return
    column, row = floor.door
    x, y = column * TILE, PLAYFIELD_TOP + (row - 1) * TILE
    sprite("Open door" if ram[DOOR_OPEN] else "Locked door", x, y, False)
    if ram[DOOR_OPEN] and ram[FRAME] // 6 % 2:
        pyxel.pset(x + 4 + ram[FRAME] // 3 % 8, y + 10 + ram[FRAME] % 14, WHITE)


def draw_scenery(ram: bytes, floor: Floor, look: int) -> None:
    theme = THEMES[look]
    draw_backdrop(floor, theme, ram[FRAME])
    draw_set_piece(look, ram[ROOM], ram[FRAME])
    draw_door(ram, floor)
    swapped(theme.tile_swaps())
    draw_tiles(ram, floor, theme, True)
    pyxel.pal()
    draw_tiles(ram, floor, theme, False)
