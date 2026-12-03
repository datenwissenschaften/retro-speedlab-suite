from retrospeedlab.games.fusehop.codes import DROP, EMPTY_JAR, KICK, LANDING, LIT_JAR, SLIDING_JAR, STEPS
from retrospeedlab.games.fusehop.effects import signal
from retrospeedlab.games.fusehop.grid import kind, tile_center
from retrospeedlab.games.fusehop.layout import (
    CAPACITY,
    FUSE,
    JAR_DIRECTION,
    JAR_FUSE,
    JAR_OFFSET,
    JAR_SIZE,
    JAR_STATE,
    JAR_TILE,
    JARS,
)
from retrospeedlab.games.fusehop.tuning import JAR_SLOTS
from retrospeedlab.games.shared.ram import Memory

SLOTS = tuple(JARS + slot * JAR_SIZE for slot in range(JAR_SLOTS))


def clear_jars(ram: bytearray) -> None:
    ram[JARS : JARS + JAR_SLOTS * JAR_SIZE] = bytes(JAR_SLOTS * JAR_SIZE)


def live(ram: Memory, slot: int) -> bool:
    return ram[slot + JAR_STATE] != EMPTY_JAR


def live_slots(ram: Memory) -> list[int]:
    return [slot for slot in SLOTS if ram[slot + JAR_STATE] != EMPTY_JAR]


def jar_at(ram: Memory, tile: int) -> int | None:
    for slot in SLOTS:
        if ram[slot + JAR_STATE] != EMPTY_JAR and ram[slot + JAR_TILE] == tile:
            return slot
    return None


def jar_point(ram: Memory, slot: int) -> tuple[int, int]:
    x, y = tile_center(ram[slot + JAR_TILE])
    if ram[slot + JAR_STATE] != SLIDING_JAR:
        return x, y
    step_x, step_y = STEPS[ram[slot + JAR_DIRECTION] % len(STEPS)]
    offset = ram[slot + JAR_OFFSET]
    return x + step_x * offset, y + step_y * offset


def drop_jar(ram: bytearray, tile: int) -> bool:
    if kind(ram, tile) not in LANDING or jar_at(ram, tile) is not None:
        return False
    if len(live_slots(ram)) >= ram[CAPACITY]:
        return False
    slot = next(slot for slot in SLOTS if not live(ram, slot))
    ram[slot + JAR_STATE], ram[slot + JAR_TILE], ram[slot + JAR_FUSE] = LIT_JAR, tile, ram[FUSE]
    ram[slot + JAR_DIRECTION], ram[slot + JAR_OFFSET] = 0, 0
    signal(ram, DROP)
    return True


def kick_jar(ram: bytearray, tile: int, direction: int) -> bool:
    slot = jar_at(ram, tile)
    if slot is None or ram[slot + JAR_STATE] != LIT_JAR:
        return False
    ram[slot + JAR_STATE], ram[slot + JAR_DIRECTION], ram[slot + JAR_OFFSET] = SLIDING_JAR, direction, 0
    signal(ram, KICK)
    return True
