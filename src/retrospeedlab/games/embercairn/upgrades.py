from retrospeedlab.games.embercairn.codes import BROTH, CURSOR, HEART, PLAY, TAKE, UPGRADE_KINDS
from retrospeedlab.games.embercairn.effects import signal
from retrospeedlab.games.embercairn.layout import CURSOR as CURSOR_AT
from retrospeedlab.games.embercairn.layout import (
    MAX_WARMTH,
    MODE,
    OPTION_COUNT,
    OPTIONS,
    PENDING,
    RANK,
    RNG,
    TOTAL,
    UPGRADES,
    WARMTH,
)
from retrospeedlab.games.embercairn.tuning import WARMTH_LIMIT
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import DOWN, UP, A
from retrospeedlab.games.shared.ram import Memory, word

CAPS = (4, 3, 3, 3, 3, 3, 2, 3, 2)
FIRST_STEP, STEP_GROWTH = 5, 5
BROTH_WARMTH = 2
BYTE = 0xFF


def level(ram: Memory, kind: int) -> int:
    return ram[UPGRADES + kind]


def threshold(rank: int) -> int:
    return FIRST_STEP * (rank + 1) + STEP_GROWTH * rank * (rank + 1) // 2


def grant_ranks(ram: bytearray) -> None:
    while ram[RANK] < BYTE and word(ram, TOTAL) >= threshold(ram[RANK]):
        ram[RANK] += 1
        ram[PENDING] = min(BYTE, ram[PENDING] + 1)


def roll_options(ram: bytearray) -> None:
    open_kinds = [kind for kind in range(UPGRADE_KINDS) if level(ram, kind) < CAPS[kind]]
    for index in range(OPTION_COUNT):
        if open_kinds:
            ram[OPTIONS + index] = open_kinds.pop(next_random(ram, RNG) % len(open_kinds))
        else:
            ram[OPTIONS + index] = BROTH
    ram[CURSOR_AT] = 0


def take(ram: bytearray, kind: int) -> None:
    if kind == BROTH:
        ram[WARMTH] = min(ram[MAX_WARMTH], ram[WARMTH] + BROTH_WARMTH)
        return
    ram[UPGRADES + kind] = min(CAPS[kind], level(ram, kind) + 1)
    if kind == HEART:
        ram[MAX_WARMTH] = min(WARMTH_LIMIT, ram[MAX_WARMTH] + 1)
        ram[WARMTH] = ram[MAX_WARMTH]


def update_pick(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & (UP | DOWN):
        step = -1 if pressed & UP else 1
        ram[CURSOR_AT] = (ram[CURSOR_AT] + step) % OPTION_COUNT
        signal(ram, CURSOR)
    if not pressed & A:
        return
    take(ram, ram[OPTIONS + ram[CURSOR_AT] % OPTION_COUNT])
    signal(ram, TAKE)
    ram[PENDING] = max(0, ram[PENDING] - 1)
    if ram[PENDING]:
        roll_options(ram)
    else:
        ram[MODE] = PLAY
