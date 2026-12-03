from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.counterfall.codes import WALL
from retrospeedlab.games.counterfall.endless_rooms import CACHED_LEVELS, endless_level
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import AREA, ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, ROOM
from retrospeedlab.games.counterfall.tuning import CELL_COUNT, COLUMNS, ROWS
from retrospeedlab.games.counterfall.world_map import ROOMS
from retrospeedlab.games.shared.ram import Memory, word

BRICK_SALT = 3


@dataclass(slots=True, frozen=True)
class WallLook:
    cell: int
    name: str
    open_sides: tuple[bool, bool, bool, bool]


def is_wall(room: Room, row: int, column: int) -> bool:
    row, column = min(ROWS - 1, max(0, row)), min(COLUMNS - 1, max(0, column))
    return room.tiles[row * COLUMNS + column] == WALL


def wall_look(room: Room, cell: int) -> WallLook:
    row, column = divmod(cell, COLUMNS)
    sides = (
        not is_wall(room, row - 1, column),
        not is_wall(room, row + 1, column),
        not is_wall(room, row, column - 1),
        not is_wall(room, row, column + 1),
    )
    near = any(not is_wall(room, row + dy, column + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))
    name = ("Wall A" if (row + column * BRICK_SALT) % 2 else "Wall B") if near else "Wall deep"
    return WallLook(cell, name, sides)


def room_walls(room: Room) -> tuple[WallLook, ...]:
    return tuple(wall_look(room, cell) for cell in range(CELL_COUNT) if room.tiles[cell] == WALL)


WALLS = tuple(tuple(room_walls(room) for room in area) for area in ROOMS)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_walls(seed: int, number: int) -> tuple[tuple[WallLook, ...], ...]:
    return tuple(room_walls(room) for room in endless_level(seed, number).rooms)


def current_walls(ram: Memory) -> tuple[WallLook, ...]:
    if ram[ENDLESS]:
        return endless_walls(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))[ram[ROOM]]
    return WALLS[ram[AREA]][ram[ROOM]]
