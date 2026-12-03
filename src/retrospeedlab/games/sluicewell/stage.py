from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.sluicewell.endless_levels import endless_lock
from retrospeedlab.games.sluicewell.layout import CLEARED, ENDLESS, LOCK, RUN_SEED
from retrospeedlab.games.sluicewell.locks import FINAL_LOCK, LOCKS, Lock


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def current_lock(ram: Memory) -> Lock:
    if in_endless(ram):
        return endless_lock(word(ram, RUN_SEED), cleared(ram))
    return LOCKS[min(ram[LOCK], FINAL_LOCK)]


def in_final_lock(ram: Memory) -> bool:
    return not in_endless(ram) and ram[LOCK] == FINAL_LOCK
