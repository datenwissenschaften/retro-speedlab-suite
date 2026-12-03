from retrospeedlab.games.keytooth.codes import (
    CHIP,
    DENY,
    EAST,
    LOCK,
    LOCK_BANNER,
    NORTH,
    SNAP,
    SOUTH,
    STAIRS,
    WAX,
    WEST,
)
from retrospeedlab.games.keytooth.effects import FREE, LOSS, banner, burst, popup, shake, signal
from retrospeedlab.games.keytooth.harm import hero_point
from retrospeedlab.games.keytooth.layout import DENY_TIMER, DOORS, OPENED, ROOM, TEETH, WAX_USED
from retrospeedlab.games.keytooth.plans import FloorPlan, RoomPlan, required_edge
from retrospeedlab.games.keytooth.stage import END_DOOR_COLUMNS, LAST_COLUMN, LAST_ROW, SIDE_DOOR_ROWS, door_tile
from retrospeedlab.games.keytooth.tine import owns
from retrospeedlab.games.keytooth.tuning import HERO_HALF, ROOM_HEIGHT, ROOM_WIDTH, TILE
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP
from retrospeedlab.games.shared.ram import set_triple, triple

DIRECTIONS = (EAST, WEST, NORTH, SOUTH)
PUSHES = {EAST: RIGHT, WEST: LEFT, NORTH: UP, SOUTH: DOWN}
CONTACT = HERO_HALF + 2
EXIT_MARGIN = 2
DENY_FRAMES = 40
SNAP_SHAKE = 6
CHIP_SPREAD = 8
STAIRS_REACH = 8
HALF_TILE = TILE // 2
SIDE_SPAN = (SIDE_DOOR_ROWS[0] * TILE, (SIDE_DOOR_ROWS[-1] + 1) * TILE)
END_SPAN = (END_DOOR_COLUMNS[0] * TILE, (END_DOOR_COLUMNS[-1] + 1) * TILE)
BYTE = 0xFF


def door_center(direction: int) -> tuple[int, int]:
    middle_x, middle_y = sum(END_SPAN) // 2, sum(SIDE_SPAN) // 2
    if direction == EAST:
        return LAST_COLUMN * TILE + HALF_TILE, middle_y
    if direction == WEST:
        return HALF_TILE, middle_y
    if direction == NORTH:
        return middle_x, HALF_TILE
    return middle_x, LAST_ROW * TILE + HALF_TILE


def against(direction: int, x: int, y: int) -> bool:
    if direction in (EAST, WEST):
        beside = x >= LAST_COLUMN * TILE - CONTACT if direction == EAST else x <= TILE + CONTACT
        return beside and SIDE_SPAN[0] <= y < SIDE_SPAN[1]
    beside = y <= TILE + CONTACT if direction == NORTH else y >= LAST_ROW * TILE - CONTACT
    return beside and END_SPAN[0] <= x < END_SPAN[1]


def refuse(ram: bytearray) -> None:
    if ram[DENY_TIMER]:
        return
    ram[DENY_TIMER] = DENY_FRAMES
    banner(ram, LOCK_BANNER, 0)
    signal(ram, DENY)


def unlock(ram: bytearray, direction: int) -> None:
    free = owns(ram, WAX) and not ram[WAX_USED]
    if not free and not ram[TEETH]:
        refuse(ram)
        return
    x, y = door_center(direction)
    if free:
        ram[WAX_USED] = 1
        popup(ram, x, y, FREE)
    else:
        ram[TEETH] -= 1
        popup(ram, x, y, LOSS)
    set_triple(ram, OPENED, triple(ram, OPENED) | 1 << required_edge(ram[ROOM], direction))
    ram[DOORS] = min(BYTE, ram[DOORS] + 1)
    burst(ram, x, y, CHIP, CHIP_SPREAD)
    shake(ram, SNAP_SHAKE)
    signal(ram, SNAP)


def knock_doors(ram: bytearray, plan: FloorPlan, held: int) -> None:
    x, y = hero_point(ram)
    for direction in DIRECTIONS:
        if held & PUSHES[direction] and against(direction, x, y) and door_tile(ram, plan, ram[ROOM], direction) == LOCK:
            unlock(ram, direction)
            return


def leaving(hero: tuple[int, int]) -> int | None:
    x, y = hero
    if x < EXIT_MARGIN:
        return WEST
    if x >= ROOM_WIDTH - EXIT_MARGIN:
        return EAST
    if y < EXIT_MARGIN:
        return NORTH
    if y >= ROOM_HEIGHT - EXIT_MARGIN:
        return SOUTH
    return None


def on_stairs(here: RoomPlan, hero: tuple[int, int]) -> bool:
    spot = here.item(STAIRS)
    if spot is None:
        return False
    x, y = spot.column * TILE + HALF_TILE, spot.row * TILE + HALF_TILE
    return abs(hero[0] - x) < STAIRS_REACH and abs(hero[1] - y) < STAIRS_REACH
