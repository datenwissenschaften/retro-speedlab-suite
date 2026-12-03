from retrospeedlab.games.caromfist.body import FOE_BASES, arena
from retrospeedlab.games.caromfist.codes import NONE, SPAWN
from retrospeedlab.games.caromfist.crews import CREWS
from retrospeedlab.games.caromfist.layout import (
    AI_RNG,
    FOE_COOL,
    FOE_FACING,
    FOE_FLASH,
    FOE_HOLD,
    FOE_HP,
    FOE_KIND,
    FOE_SIZE,
    FOE_STATE,
    FOE_TIMER,
    FOE_X,
    FOE_Y,
)
from retrospeedlab.games.caromfist.tuning import BELT_BOTTOM, BELT_TOP, SPAWN_FRAMES
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_word

THINK_BASE, THINK_SPREAD = 40, 60
ENTRY_INSET = 4
BELT_SPAN = BELT_BOTTOM - BELT_TOP + 1


def free_slot(ram: Memory) -> int | None:
    return next((base for base in FOE_BASES if ram[base + FOE_KIND] == NONE), None)


def think(ram: bytearray, base: int) -> None:
    holds = CREWS[ram[base + FOE_KIND]].holds
    ram[base + FOE_HOLD] = holds[next_random(ram, AI_RNG) % len(holds)]
    ram[base + FOE_TIMER] = THINK_BASE + next_random(ram, AI_RNG) % THINK_SPREAD


def spawn_foe(ram: bytearray, kind: int, from_left: bool) -> bool:
    base = free_slot(ram)
    if base is None:
        return False
    left, right = arena(ram)
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    ram[base + FOE_KIND], ram[base + FOE_STATE], ram[base + FOE_HP] = kind, SPAWN, CREWS[kind].health
    set_word(ram, base + FOE_X, left + ENTRY_INSET if from_left else right - ENTRY_INSET)
    ram[base + FOE_Y] = BELT_TOP + next_random(ram, AI_RNG) % BELT_SPAN
    ram[base + FOE_FACING] = 0 if from_left else 1
    ram[base + FOE_TIMER], ram[base + FOE_FLASH] = SPAWN_FRAMES, SPAWN_FRAMES
    ram[base + FOE_HOLD], ram[base + FOE_COOL] = CREWS[kind].holds[0], CREWS[kind].cooldown
    return True
