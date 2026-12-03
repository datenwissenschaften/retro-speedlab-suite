from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.codes import PIT, TIMBER, WALL
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROWS

WORN_EVERY = 5
WORN_SALT = 7


def wall_look(room: Room, cell: int) -> str:
    below = cell + COLUMNS
    if below >= COLUMNS * ROWS or room.tiles[below] in (WALL, TIMBER):
        return "Wall top"
    return "Wall face"


def ground_look(room: Room, cell: int) -> str:
    code = room.tiles[cell]
    if code == WALL:
        return wall_look(room, cell)
    if code == PIT:
        return "Pit" if cell >= COLUMNS and room.tiles[cell - COLUMNS] == PIT else "Pit lip"
    return "Worn floor" if (cell * WORN_SALT + cell // COLUMNS) % WORN_EVERY == 0 else "Floor"


def room_looks(room: Room) -> tuple[str, ...]:
    return tuple(ground_look(room, cell) for cell in range(COLUMNS * ROWS))
