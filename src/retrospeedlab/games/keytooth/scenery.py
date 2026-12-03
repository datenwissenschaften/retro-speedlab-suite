import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.codes import ALTAR, BAR, BLOCK, LOCK, SPIKES, STAIRS, TOOTH, WALL
from retrospeedlab.games.keytooth.draw import glow, recolor, solid_tile, sprite
from retrospeedlab.games.keytooth.grounds import draw_floor, torch
from retrospeedlab.games.keytooth.layout import ALTAR_USED
from retrospeedlab.games.keytooth.palette import GOLD
from retrospeedlab.games.keytooth.pickups import orb_centers, room_tooth_taken
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.sheet import RELIC_ICONS
from retrospeedlab.games.keytooth.stage import END_DOOR_COLUMNS, SIDE_DOOR_ROWS, tile_in
from retrospeedlab.games.keytooth.themes import THEMES, Theme
from retrospeedlab.games.keytooth.tuning import COLUMNS, ROWS, TILE
from retrospeedlab.games.shared.ram import Memory

TORCH_EVERY = 4
TORCH_COLUMN = 2
TORCH_DROP = 10
BOB_SPEED = 10
ICON_HALF = 4
ORB_LIFT = 10
GLOW_RADIUS = 9
GLOW_ALPHA = 0.25
KEYHOLE_SPOTS = frozenset(
    {
        (0, SIDE_DOOR_ROWS[1]),
        (COLUMNS - 1, SIDE_DOOR_ROWS[1]),
        (END_DOOR_COLUMNS[0], 0),
        (END_DOOR_COLUMNS[0], ROWS - 1),
    }
)


def draw_tile(code: int, column: int, row: int, x: int, y: int, theme: Theme) -> None:
    if code == WALL:
        recolor(theme.wall)
        solid_tile("Wall", x, y)
    elif code == LOCK:
        solid_tile("Keyhole" if (column, row) in KEYHOLE_SPOTS else "Door", x, y)
    else:
        if code == SPIKES:
            recolor(theme.floor)
            solid_tile("Spikes", x, y)
            pyxel.pal()
        if code == BLOCK:
            recolor(theme.wall)
            sprite(theme.block, x, y, False)
        elif code == BAR:
            solid_tile("Bars", x, y)
    pyxel.pal()


def draw_ground(ram: Memory, plan: FloorPlan, index: int, left: int, top: int) -> None:
    theme = THEMES[plan.theme]
    for row in range(ROWS):
        for column in range(COLUMNS):
            code = tile_in(ram, plan, index, column, row)
            x, y = left + column * TILE, top + row * TILE
            draw_tile(code, column, row, x, y, theme)
            if code == WALL and row == 0 and column % TORCH_EVERY == TORCH_COLUMN:
                torch(x + TILE // 2, y + TORCH_DROP, theme.accent, ram[at.FRAME] + column)


def bob(frame: int) -> int:
    return frame // BOB_SPEED % 2


def draw_altar(ram: Memory, plan: FloorPlan, column: int, row: int, left: int, top: int, frame: int) -> None:
    sprite("Altar", left + column * TILE, top + row * TILE, False)
    for relic, (x, y) in zip(plan.relics, orb_centers(column, row), strict=True):
        sprite("Pedestal", left + x - TILE // 2, top + y - TILE // 2, False)
        if ram[ALTAR_USED]:
            continue
        glow(left + x, top + y - ORB_LIFT // 2, GLOW_RADIUS, GOLD, GLOW_ALPHA)
        sprite(RELIC_ICONS[relic], left + x - ICON_HALF, top + y - ORB_LIFT - bob(frame), False)


def draw_items(ram: Memory, plan: FloorPlan, index: int, left: int, top: int, frame: int) -> None:
    for item in plan.room(index).items:
        x, y = left + item.column * TILE, top + item.row * TILE
        if item.kind == STAIRS:
            solid_tile("Stairs", x, y)
        elif item.kind == ALTAR:
            draw_altar(ram, plan, item.column, item.row, left, top, frame)
        elif item.kind == TOOTH and not room_tooth_taken(ram, index):
            glow(x + TILE // 2, y + TILE // 2, GLOW_RADIUS - 3, GOLD, GLOW_ALPHA)
            sprite("Tooth", x + ICON_HALF, y + ICON_HALF - bob(frame), False)


def draw_room(ram: Memory, plan: FloorPlan, index: int, left: int, top: int) -> None:
    frame = ram[at.FRAME]
    draw_floor(plan.theme, index, left, top, frame)
    draw_ground(ram, plan, index, left, top)
    draw_items(ram, plan, index, left, top, frame)
