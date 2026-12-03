from retrospeedlab.games.counterfall.endless_rooms import area_of
from retrospeedlab.games.counterfall.layout import (
    AREA,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_LIVES,
    ENDLESS_SEED,
    FRAME,
    RNG,
    TIMER,
)
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.ram import Memory, set_word, triple, word

LIVES_START = 3
LIVES_LIMIT = 5


def run_seed(ram: Memory) -> int:
    return level_seed(word(ram, ENDLESS_SEED) ^ word(ram, RNG) ^ triple(ram, TIMER), ram[FRAME])


def begin_endless(ram: bytearray, seed: int) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, 0)
    ram[ENDLESS_LIVES] = LIVES_START
    ram[AREA] = area_of(0)


def next_endless_level(ram: bytearray) -> None:
    cleared = word(ram, ENDLESS_CLEARED) + 1
    set_word(ram, ENDLESS_CLEARED, cleared)
    ram[ENDLESS_LIVES] = min(LIVES_LIMIT, ram[ENDLESS_LIVES] + 1)
    ram[AREA] = area_of(cleared)


def out_of_lives(ram: bytearray) -> bool:
    ram[ENDLESS_LIVES] -= 1
    return not ram[ENDLESS_LIVES]
