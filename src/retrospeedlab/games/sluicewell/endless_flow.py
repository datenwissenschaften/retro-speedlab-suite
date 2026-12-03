from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.sluicewell.layout import CLEARED, ENDLESS, FRAME, RUN_SEED, TITLE_CLOCK


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, RUN_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, CLEARED, 0)


def close_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 0
