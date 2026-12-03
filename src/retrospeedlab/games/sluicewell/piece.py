from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.sluicewell.layout import STONE, STONE_X, STONE_Y, TURN_STATE
from retrospeedlab.games.sluicewell.stones import KICKS, TURNS, Cell, stone_cells
from retrospeedlab.games.sluicewell.tuning import POSITION_BIAS
from retrospeedlab.games.sluicewell.well import blocked


def stone_x(ram: Memory) -> int:
    return ram[STONE_X] - POSITION_BIAS


def stone_y(ram: Memory) -> int:
    return ram[STONE_Y] - POSITION_BIAS


def place(ram: bytearray, x: int, y: int) -> None:
    ram[STONE_X], ram[STONE_Y] = x + POSITION_BIAS, y + POSITION_BIAS


def cells_at(kind: int, turn: int, x: int, y: int) -> list[Cell]:
    return [(x + dx, y + dy) for dx, dy in stone_cells(kind, turn)]


def active_cells(ram: Memory) -> list[Cell]:
    return cells_at(ram[STONE], ram[TURN_STATE], stone_x(ram), stone_y(ram))


def fits(ram: Memory, kind: int, turn: int, spot: Cell) -> bool:
    return not any(blocked(ram, x, y) for x, y in cells_at(kind, turn, *spot))


def try_move(ram: bytearray, dx: int, dy: int) -> bool:
    spot = (stone_x(ram) + dx, stone_y(ram) + dy)
    if not fits(ram, ram[STONE], ram[TURN_STATE], spot):
        return False
    place(ram, *spot)
    return True


def try_turn(ram: bytearray, delta: int) -> bool:
    turn = (ram[TURN_STATE] + delta) % TURNS
    for dx, dy in KICKS:
        spot = (stone_x(ram) + dx, stone_y(ram) + dy)
        if fits(ram, ram[STONE], turn, spot):
            ram[TURN_STATE] = turn
            place(ram, *spot)
            return True
    return False


def can_drop(ram: Memory) -> bool:
    return fits(ram, ram[STONE], ram[TURN_STATE], (stone_x(ram), stone_y(ram) + 1))


def lowest_row(ram: Memory) -> int:
    return max(y for _, y in active_cells(ram))


def landing_row(ram: Memory) -> int:
    kind, turn, x, y = ram[STONE], ram[TURN_STATE], stone_x(ram), stone_y(ram)
    while fits(ram, kind, turn, (x, y + 1)):
        y += 1
    return y
