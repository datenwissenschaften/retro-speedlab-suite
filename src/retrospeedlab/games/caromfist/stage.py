from retrospeedlab.games.caromfist.districts import BOSS_LOCK, DISTRICTS, LAST_DISTRICT, Boss, District, Lock
from retrospeedlab.games.caromfist.endless_locks import endless_lock
from retrospeedlab.games.caromfist.layout import CLEARED, DISTRICT, ENDLESS, LOCK, RUN_SEED
from retrospeedlab.games.shared.ram import Memory, word

LOCKS_PER_THEME = 3


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def district_index(ram: Memory) -> int:
    return min(ram[DISTRICT], LAST_DISTRICT)


def lock_index(ram: Memory) -> int:
    return min(ram[LOCK], BOSS_LOCK)


def district(ram: Memory) -> District:
    return DISTRICTS[district_index(ram)]


def theme(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) // LOCKS_PER_THEME % len(DISTRICTS)
    return district_index(ram)


def at_boss(ram: Memory) -> bool:
    return not in_endless(ram) and ram[LOCK] >= BOSS_LOCK


def current_boss(ram: Memory) -> Boss:
    return district(ram).boss


def current_lock(ram: Memory) -> Lock:
    if in_endless(ram):
        return endless_lock(word(ram, RUN_SEED), cleared(ram))
    return district(ram).locks[lock_index(ram)]


def last_district(ram: Memory) -> bool:
    return ram[DISTRICT] >= LAST_DISTRICT
