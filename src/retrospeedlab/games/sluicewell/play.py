from retrospeedlab.games.sluicewell.codes import FALLING, IDLE, PLUNGING
from retrospeedlab.games.sluicewell.control import buffer_inputs, steer
from retrospeedlab.games.sluicewell.fall import fall, plunge
from retrospeedlab.games.sluicewell.layout import ACTIVE, ENTRY_TIMER, FLASH_TIMER, ROWS_CLEARED
from retrospeedlab.games.sluicewell.settle import settle, surge, surge_due
from retrospeedlab.games.sluicewell.skyline import survey
from retrospeedlab.games.sluicewell.spawn import spawn_stone
from retrospeedlab.games.sluicewell.stage import current_lock
from retrospeedlab.games.sluicewell.transitions import jam, lock_cleared
from retrospeedlab.games.sluicewell.tuning import ENTRY_FRAMES, ROW_ENTRY_FRAMES


def landed(ram: bytearray, held: int) -> bool:
    if ram[ACTIVE] == FALLING:
        return fall(ram, held)
    if ram[ACTIVE] == PLUNGING:
        return plunge(ram)
    return False


def next_stone(ram: bytearray) -> None:
    if ram[ROWS_CLEARED] >= current_lock(ram).quota:
        lock_cleared(ram)
    elif surge_due(ram) and not surge(ram):
        jam(ram)
    else:
        ram[ENTRY_TIMER] = ROW_ENTRY_FRAMES if ram[FLASH_TIMER] else ENTRY_FRAMES
    survey(ram)


def enter(ram: bytearray) -> None:
    ram[ENTRY_TIMER] = max(0, ram[ENTRY_TIMER] - 1)
    if not ram[ENTRY_TIMER] and not spawn_stone(ram):
        jam(ram)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    if ram[ACTIVE] == FALLING:
        steer(ram, held, pressed)
    else:
        buffer_inputs(ram, held, pressed)
    if ram[ACTIVE] == IDLE:
        enter(ram)
        return
    if not landed(ram, held):
        return
    if settle(ram):
        next_stone(ram)
    else:
        jam(ram)
