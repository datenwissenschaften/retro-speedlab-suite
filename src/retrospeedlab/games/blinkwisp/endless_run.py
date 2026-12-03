from retrospeedlab.games.blinkwisp.areas import BOSS_AREA
from retrospeedlab.games.blinkwisp.layout import AREA, ENDLESS, ENDLESS_CLEARED, ENDLESS_LIVES, ENDLESS_SEED, RNG
from retrospeedlab.games.blinkwisp.tuning import ENDLESS_LIVES as LIFE_COUNT
from retrospeedlab.games.shared.ram import Memory, set_word, word

THEMES = BOSS_AREA


def endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS], ram[ENDLESS_LIVES] = 1, LIFE_COUNT
    set_word(ram, ENDLESS_SEED, word(ram, RNG))
    set_word(ram, ENDLESS_CLEARED, 0)


def next_level(ram: bytearray) -> None:
    set_word(ram, ENDLESS_CLEARED, cleared(ram) + 1)
    ram[AREA] = cleared(ram) % THEMES


def spend_life(ram: bytearray) -> bool:
    ram[ENDLESS_LIVES] -= 1
    return not ram[ENDLESS_LIVES]
