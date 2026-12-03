from retrospeedlab.games.shared.ram import set_triple, set_word, triple
from retrospeedlab.games.sluicewell.bag import next_kind, shuffle_in
from retrospeedlab.games.sluicewell.codes import FALLING, IDLE
from retrospeedlab.games.sluicewell.control import apply_buffer
from retrospeedlab.games.sluicewell.layout import (
    ACTIVE,
    BUFFER_DROP,
    BUFFER_SHIFT,
    BUFFER_TURN,
    FALL_TIMER,
    REST_TIMER,
    ROWS_CLEARED,
    SINK_TIMER,
    SPLASHED,
    SPLIT_START,
    STONE,
    STONES_PLACED,
    SURGE_TIMER,
    TIMER,
    TURN_STATE,
    WATER,
)
from retrospeedlab.games.sluicewell.piece import fits, place
from retrospeedlab.games.sluicewell.skyline import survey
from retrospeedlab.games.sluicewell.stage import current_lock
from retrospeedlab.games.sluicewell.stones import spawn_column, spawn_row
from retrospeedlab.games.sluicewell.well import lay_debris

STONE_STATE = (FALL_TIMER, REST_TIMER, SINK_TIMER, SPLASHED)
BUFFER = (BUFFER_TURN, BUFFER_SHIFT, BUFFER_DROP)


def spawn_stone(ram: bytearray) -> bool:
    kind = next_kind(ram)
    spot = (spawn_column(kind), spawn_row(kind))
    ram[STONE], ram[TURN_STATE] = kind, 0
    place(ram, *spot)
    for address in STONE_STATE:
        ram[address] = 0
    if not fits(ram, kind, 0, spot):
        return False
    ram[ACTIVE] = FALLING
    apply_buffer(ram)
    return True


def begin_lock(ram: bytearray) -> None:
    lock = current_lock(ram)
    lay_debris(ram, lock.debris)
    survey(ram)
    ram[WATER], ram[ROWS_CLEARED], ram[SURGE_TIMER], ram[ACTIVE] = lock.water, 0, lock.surge, IDLE
    set_word(ram, STONES_PLACED, 0)
    for address in BUFFER:
        ram[address] = 0
    shuffle_in(ram, lock.seed)
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
