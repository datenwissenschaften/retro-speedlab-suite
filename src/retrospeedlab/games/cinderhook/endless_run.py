from retrospeedlab.games.cinderhook.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, FRAME, LIVES, STAGE, TIMER
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE
from retrospeedlab.games.cinderhook.tuning import COUNT_LIMIT
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.ram import set_word, word

START_LIVES = 3
MAX_LIVES = 5


def begin_endless(ram: bytearray) -> None:
    set_word(ram, ENDLESS_SEED, level_seed(word(ram, TIMER), ram[FRAME]))
    set_word(ram, ENDLESS_CLEARED, 0)
    ram[ENDLESS], ram[LIVES] = 1, START_LIVES


def spend_life(ram: bytearray) -> bool:
    ram[LIVES] -= 1
    return not ram[LIVES]


def next_endless_level(ram: bytearray) -> None:
    cleared = min(COUNT_LIMIT, word(ram, ENDLESS_CLEARED) + 1)
    set_word(ram, ENDLESS_CLEARED, cleared)
    ram[STAGE], ram[LIVES] = cleared % BOSS_STAGE, min(MAX_LIVES, ram[LIVES] + 1)
