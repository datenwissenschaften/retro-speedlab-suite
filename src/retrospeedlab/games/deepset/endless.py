from retrospeedlab.games.deepset.endless_levels import EndlessLevel, endless_level
from retrospeedlab.games.deepset.layout import (
    DEPTH,
    DEPTH_DEATHS,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_LIVES,
    ENDLESS_SEED,
    FRAME,
    RNG,
    TIMER,
)
from retrospeedlab.games.shared.ram import Memory, set_word, triple, word

START_LIVES = 3
WORD = 0xFFFF
BYTE_BITS = 8


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def run_seed(ram: Memory) -> int:
    return (word(ram, RNG) ^ ram[FRAME] << BYTE_BITS ^ triple(ram, TIMER)) & WORD


def run_level(ram: Memory) -> EndlessLevel:
    return endless_level(word(ram, ENDLESS_SEED), cleared(ram))


def enter_level(ram: bytearray) -> None:
    theme = run_level(ram).theme
    ram[DEPTH], ram[DEPTH_DEATHS + theme] = theme, 0


def enter_endless(ram: bytearray, seed: int) -> None:
    ram[ENDLESS], ram[ENDLESS_LIVES] = 1, START_LIVES
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, 0)
    enter_level(ram)


def next_level(ram: bytearray) -> None:
    set_word(ram, ENDLESS_CLEARED, min(WORD, cleared(ram) + 1))
    enter_level(ram)


def lose_life(ram: bytearray) -> bool:
    ram[ENDLESS_LIVES] -= 1
    return not ram[ENDLESS_LIVES]
