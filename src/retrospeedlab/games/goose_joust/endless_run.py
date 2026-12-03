from retrospeedlab.games.goose_joust.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, RNG
from retrospeedlab.games.goose_joust.stage import cleared
from retrospeedlab.games.goose_joust.tuning import COUNT_LIMIT
from retrospeedlab.games.shared.ram import set_word, word


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, word(ram, RNG))
    set_word(ram, ENDLESS_CLEARED, 0)


def next_endless_arena(ram: bytearray) -> None:
    set_word(ram, ENDLESS_CLEARED, min(COUNT_LIMIT, cleared(ram) + 1))


def close_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 0
