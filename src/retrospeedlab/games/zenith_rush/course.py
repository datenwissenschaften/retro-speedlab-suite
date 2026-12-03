from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.zenith_rush.endless_stages import endless_stage
from retrospeedlab.games.zenith_rush.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_END, ENDLESS_SEED, LEVEL
from retrospeedlab.games.zenith_rush.stages import STAGES, Stage

CLEARED_LIMIT = 0xFFFF


def endless_on(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def current_stage(ram: Memory) -> Stage:
    if ram[ENDLESS]:
        return endless_stage(word(ram, ENDLESS_SEED), cleared(ram))
    return STAGES[ram[LEVEL]]


def begin_endless(ram: bytearray, seed: int) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, 0)


def count_clear(ram: bytearray) -> None:
    set_word(ram, ENDLESS_CLEARED, min(CLEARED_LIMIT, cleared(ram) + 1))


def leave_endless(ram: bytearray) -> None:
    ram[ENDLESS:ENDLESS_END] = bytes(ENDLESS_END - ENDLESS)
