from retrospeedlab.games.keytooth.codes import BAR, EAST, FLOOR, LOCK, LOCKED, NORTH, SOUTH, WALL, WEST
from retrospeedlab.games.keytooth.endless_floors import endless_floor
from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.layout import CLEARED, DEPTH, ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, OPENED, ROOM
from retrospeedlab.games.keytooth.plans import FloorPlan, door_kind, edge_of
from retrospeedlab.games.keytooth.shapes import INTERIOR_COLUMNS, INTERIOR_ROWS, shape_tile
from retrospeedlab.games.shared.ram import Memory, triple, word

SIDE_DOOR_ROWS = (5, 6, 7)
END_DOOR_COLUMNS = (7, 8)
LAST_COLUMN, LAST_ROW = INTERIOR_COLUMNS + 1, INTERIOR_ROWS + 1


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def floor_plan(ram: Memory) -> FloorPlan:
    if in_endless(ram):
        return endless_floor(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    return FLOORS[ram[DEPTH]]


def gap_direction(column: int, row: int) -> int | None:
    if row in SIDE_DOOR_ROWS:
        if column <= 0:
            return WEST
        if column >= LAST_COLUMN:
            return EAST
    if column in END_DOOR_COLUMNS:
        if row <= 0:
            return NORTH
        if row >= LAST_ROW:
            return SOUTH
    return None


def opened(ram: Memory, edge: int) -> bool:
    return bool(triple(ram, OPENED) >> edge & 1)


def cleared(ram: Memory, index: int) -> bool:
    return bool(word(ram, CLEARED) >> index & 1)


def barred(ram: Memory, plan: FloorPlan, index: int) -> bool:
    return plan.room(index).trap and not cleared(ram, index)


def door_tile(ram: Memory, plan: FloorPlan, index: int, direction: int) -> int:
    kind = door_kind(plan, index, direction)
    if not kind:
        return WALL
    edge = edge_of(index, direction)
    if kind == LOCKED and edge is not None and not opened(ram, edge):
        return LOCK
    return BAR if barred(ram, plan, index) else FLOOR


def tile_in(ram: Memory, plan: FloorPlan, index: int, column: int, row: int) -> int:
    if 0 < column < LAST_COLUMN and 0 < row < LAST_ROW:
        return shape_tile(plan.room(index).shape, column, row)
    direction = gap_direction(column, row)
    return WALL if direction is None else door_tile(ram, plan, index, direction)


def tile_at(ram: Memory, plan: FloorPlan, column: int, row: int) -> int:
    return tile_in(ram, plan, ram[ROOM], column, row)
