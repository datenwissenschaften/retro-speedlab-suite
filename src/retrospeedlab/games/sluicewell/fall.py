from retrospeedlab.games.shared.pad import DOWN
from retrospeedlab.games.sluicewell.codes import BUBBLE, DROPLET, SPLASH
from retrospeedlab.games.sluicewell.effects import burst, emit, signal, spread
from retrospeedlab.games.sluicewell.layout import FALL_TIMER, REST_TIMER, SINK_TIMER, SPLASHED, WATER
from retrospeedlab.games.sluicewell.piece import active_cells, can_drop, lowest_row, try_move
from retrospeedlab.games.sluicewell.stage import current_lock
from retrospeedlab.games.sluicewell.tuning import (
    BYTE_LIMIT,
    CELL,
    LOCK_DELAY,
    SINK_FRAMES,
    SOFT_FRAMES,
    WATER_DRAG,
    WELL_LEFT,
    WELL_TOP,
)
from retrospeedlab.games.sluicewell.water import submerged, surface_y

HALF_CELL = CELL // 2
SPLASH_DROPS = 8
SPLASH_SPEED = 2


def wet(ram: bytearray) -> bool:
    return submerged(ram, lowest_row(ram))


def stone_center_x(ram: bytearray) -> int:
    columns = [x for x, _ in active_cells(ram)]
    return WELL_LEFT + (min(columns) + max(columns) + 1) * HALF_CELL


def note_water(ram: bytearray) -> None:
    if ram[SPLASHED] or not wet(ram):
        return
    ram[SPLASHED] = 1
    signal(ram, SPLASH)
    burst(ram, (stone_center_x(ram), surface_y(ram[WATER])), DROPLET, SPLASH_DROPS, SPLASH_SPEED)


def bubble(ram: bytearray) -> None:
    x, y = active_cells(ram)[0]
    emit(ram, (WELL_LEFT + x * CELL + HALF_CELL + spread(ram, 4), WELL_TOP + y * CELL), (0, -1), BUBBLE, 20)


def fall_frames(ram: bytearray, held: int) -> int:
    soaked = wet(ram)
    normal = current_lock(ram).gravity * (WATER_DRAG if soaked else 1)
    if held & DOWN:
        return min(normal, SINK_FRAMES if soaked else SOFT_FRAMES)
    return normal


def fall(ram: bytearray, held: int) -> bool:
    ram[FALL_TIMER] = min(BYTE_LIMIT, ram[FALL_TIMER] + 1)
    if ram[FALL_TIMER] >= fall_frames(ram, held):
        ram[FALL_TIMER] = 0
        if try_move(ram, 0, 1):
            ram[REST_TIMER] = 0
            note_water(ram)
            return False
    if can_drop(ram):
        ram[REST_TIMER] = 0
        return False
    ram[REST_TIMER] += 1
    return ram[REST_TIMER] >= LOCK_DELAY


def plunge(ram: bytearray) -> bool:
    while not wet(ram):
        if not try_move(ram, 0, 1):
            return True
    note_water(ram)
    if not can_drop(ram):
        return True
    ram[SINK_TIMER] = (ram[SINK_TIMER] + 1) % SINK_FRAMES
    if not ram[SINK_TIMER]:
        try_move(ram, 0, 1)
        bubble(ram)
    return False
