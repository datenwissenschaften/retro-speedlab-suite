from retrospeedlab.games.keytooth.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, RNG, TEETH
from retrospeedlab.games.keytooth.tuning import COUNT_LIMIT, FLOOR_BONUS, MAX_TEETH
from retrospeedlab.games.shared.ram import Memory, set_word, word


def floors_cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, word(ram, RNG))
    set_word(ram, ENDLESS_CLEARED, 0)


def next_floor(ram: bytearray) -> None:
    set_word(ram, ENDLESS_CLEARED, min(COUNT_LIMIT, floors_cleared(ram) + 1))
    ram[TEETH] = min(MAX_TEETH, ram[TEETH] + FLOOR_BONUS)


def close_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 0
