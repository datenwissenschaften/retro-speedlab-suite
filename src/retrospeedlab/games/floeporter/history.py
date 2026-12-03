from retrospeedlab.games.floeporter.board import move
from retrospeedlab.games.floeporter.codes import DOWN
from retrospeedlab.games.floeporter.layout import (
    ANIM_FRAMES,
    ANIM_FROM,
    CRATE_FROM,
    CRATE_TO,
    FACING,
    GRID,
    HISTORY,
    LOCK,
    MOVES,
    PORTER,
    TOTAL_MOVES,
)
from retrospeedlab.games.floeporter.stage import current_room
from retrospeedlab.games.floeporter.tuning import CELLS, COUNT_LIMIT
from retrospeedlab.games.shared.ram import set_word, word


def record(ram: bytearray, direction: int) -> None:
    ram[HISTORY + ram[MOVES]] = direction
    ram[MOVES] += 1
    set_word(ram, TOTAL_MOVES, min(COUNT_LIMIT, word(ram, TOTAL_MOVES) + 1))


def rewind(ram: bytearray, moves: int) -> None:
    room = current_room(ram)
    ram[GRID : GRID + CELLS] = room.cells
    ram[PORTER] = room.porter
    for index in range(moves):
        move(ram, ram[HISTORY + index])
    ram[MOVES], ram[FACING] = moves, ram[HISTORY + moves - 1] if moves else DOWN
    ram[ANIM_FROM], ram[ANIM_FRAMES], ram[CRATE_FROM], ram[CRATE_TO], ram[LOCK] = ram[PORTER], 0, 0, 0, 0
