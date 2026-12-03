import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall.codes import (
    BELL_POST,
    BELT_LEFT,
    BELT_RIGHT,
    GATE,
    GLASS,
    PLATE,
    SPIKE_DOWN,
    SPIKE_LEFT,
    SPIKE_RIGHT,
    SPIKE_UP,
    WALL,
)
from retrospeedlab.games.counterfall.draw import glow, recolor, sprite, tile
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.looks import WallLook, current_walls
from retrospeedlab.games.counterfall.palette import GOLD, ORANGE, SLATE, STEEL
from retrospeedlab.games.counterfall.props import draw_props
from retrospeedlab.games.counterfall.solids import tile_code
from retrospeedlab.games.counterfall.themes import THEMES, Theme
from retrospeedlab.games.counterfall.tuning import COLUMNS, ROOM_HEIGHT, ROOM_WIDTH, TILE
from retrospeedlab.games.counterfall.world_map import current_room
from retrospeedlab.games.shared.ram import Memory

SPIKE_TURNS = {SPIKE_UP: (0, False), SPIKE_DOWN: (0, True), SPIKE_RIGHT: (90, False), SPIKE_LEFT: (270, False)}
BELT_SPEED = 3
BELL_RING = 4
DORMANT_BELL = ((GOLD, STEEL), (ORANGE, SLATE))
CHAIN_GAP = 56
LINK_STEP = 6
GEAR_SPOTS = ((40, 60, 26), (190, 150, 34), (120, 20, 18), (230, 40, 14))
DRIP_GAP = 22
DRIP_SPEED = 3
DRIP_SALT = 7
PIPE_ROWS = (36, 116, 176)
PIPE_JOINT = 40
SHAFT_SPOTS = (60, 150, 240)


def draw_gears(theme: Theme, area: int, top: int, frame: int) -> None:
    pyxel.dither(0.5)
    for x, y, radius in GEAR_SPOTS:
        spin = (frame // 8 + area * 3) % 8
        pyxel.circb(x, top + y, radius, theme.haze)
        pyxel.circb(x, top + y, radius - 4, theme.haze)
        for tooth in range(8):
            angle = (tooth * 45 + spin * 6) % 360
            tx = x + int((radius + 2) * pyxel.cos(angle))
            ty = top + y + int((radius + 2) * pyxel.sin(angle))
            pyxel.rect(tx - 1, ty - 1, 3, 3, theme.haze)
    pyxel.dither(1.0)


def draw_chains(theme: Theme, area: int, top: int, frame: int) -> None:
    for x in range(area * 13 % CHAIN_GAP + 8, ROOM_WIDTH, CHAIN_GAP):
        for y in range(top, top + ROOM_HEIGHT, LINK_STEP):
            pyxel.rectb(x, y, 3, 5, theme.haze)


def draw_drips(theme: Theme, area: int, top: int, frame: int) -> None:
    draw_chains(theme, area, top, frame)
    for x in range(12, ROOM_WIDTH, DRIP_GAP):
        y = (frame * DRIP_SPEED + x * DRIP_SALT) % ROOM_HEIGHT
        pyxel.rect(x, top + y, 1, 3, SLATE)


def draw_pipes(theme: Theme, area: int, top: int, frame: int) -> None:
    for y in PIPE_ROWS:
        pyxel.rect(0, top + y, ROOM_WIDTH, 5, theme.haze)
        pyxel.line(0, top + y + 1, ROOM_WIDTH, top + y + 1, SLATE)
        for x in range((frame // 4) % PIPE_JOINT, ROOM_WIDTH, PIPE_JOINT):
            pyxel.rect(x, top + y - 1, 3, 7, SLATE)


def draw_shafts(theme: Theme, area: int, top: int, frame: int) -> None:
    pyxel.dither(0.2)
    for x in SHAFT_SPOTS:
        sway = (frame // 16 + x) % 8 - 4
        pyxel.tri(x, top, x + 24, top, x - 40 + sway, top + ROOM_HEIGHT, SLATE)
        pyxel.tri(x + 24, top, x - 40 + sway, top + ROOM_HEIGHT, x - 16 + sway, top + ROOM_HEIGHT, SLATE)
    pyxel.dither(1.0)


MOTIFS = (draw_drips, draw_chains, draw_pipes, draw_chains, draw_shafts, draw_chains)


def draw_backdrop(theme: Theme, area: int, top: int, frame: int) -> None:
    pyxel.rect(0, top, ROOM_WIDTH, ROOM_HEIGHT, theme.sky)
    draw_gears(theme, area, top, frame)
    MOTIFS[area](theme, area, top, frame)


def draw_walls(walls: tuple[WallLook, ...], top: int, theme: Theme) -> None:
    recolor(theme.wall)
    for look in walls:
        tile(look.name, look.cell % COLUMNS * TILE, top + look.cell // COLUMNS * TILE)
    pyxel.pal()
    for look in walls:
        x, y = look.cell % COLUMNS * TILE, top + look.cell // COLUMNS * TILE
        up, down, left, right = look.open_sides
        if up:
            pyxel.line(x, y, x + TILE - 1, y, theme.edge)
        if down:
            pyxel.line(x, y + TILE - 1, x + TILE - 1, y + TILE - 1, theme.glow)
        if left:
            pyxel.line(x, y, x, y + TILE - 1, theme.glow)
        if right:
            pyxel.line(x + TILE - 1, y, x + TILE - 1, y + TILE - 1, theme.glow)


def solid_above(room: Room, cell: int) -> bool:
    return cell >= COLUMNS and room.tiles[cell - COLUMNS] == WALL


def draw_bell(ram: Memory, room: Room, cell: int, x: int, y: int, frame: int) -> None:
    active = ram[at.CHECK_BELL] == room.bells[cell] + 1
    swing = (frame // BELL_RING % 2) if active and ram[at.CHECK_BELL] else 0
    if active:
        glow(x + TILE // 2, y + TILE // 2, 9, GOLD, 0.25)
    recolor(() if active else DORMANT_BELL)
    sprite("Bell", x + swing, y, False, not solid_above(room, cell), 0)
    pyxel.pal()


def draw_fixture(ram: Memory, room: Room, cell: int, code: int, frame: int, top: int) -> None:
    x, y = cell % COLUMNS * TILE, top + cell // COLUMNS * TILE
    if code in SPIKE_TURNS:
        turn, upside_down = SPIKE_TURNS[code]
        sprite("Spike", x, y, False, upside_down, turn)
    elif code in (BELT_LEFT, BELT_RIGHT):
        step = frame // BELT_SPEED % 4
        tile(f"Belt {(step if code == BELT_LEFT else 3 - step) + 1}", x, y)
    elif code == GATE:
        tile("Gate", x, y)
    elif code == PLATE:
        pressed = ram[at.PLATES] >> room.plates[cell] & 1
        sprite("Plate pressed" if pressed else "Plate", x, y, False, not solid_above(room, cell), 0)
    elif code == GLASS:
        tile("Glass", x, y)
    elif code == BELL_POST:
        draw_bell(ram, room, cell, x, y, frame)


def draw_room(ram: Memory, top: int, frame: int) -> None:
    area = ram[at.AREA]
    room = current_room(ram)
    theme = THEMES[area]
    draw_backdrop(theme, area, top, frame)
    draw_props(room, area, theme, top, frame)
    draw_walls(current_walls(ram), top, theme)
    for cell, code in enumerate(room.tiles):
        if code != WALL and code:
            shown = tile_code(ram, room, cell)
            if shown:
                draw_fixture(ram, room, cell, shown, frame, top)
