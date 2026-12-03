from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.endless_chambers import endless_chamber
from retrospeedlab.games.fusehop.layout import CHAMBER, CLEARED, ENDLESS, MINE, RUN_SEED
from retrospeedlab.games.fusehop.mines import LAST_MINE, MINES
from retrospeedlab.games.fusehop.tuning import CHAMBERS_PER_MINE
from retrospeedlab.games.shared.ram import Memory, word


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def mine_index(ram: Memory) -> int:
    return min(ram[MINE], LAST_MINE)


def chamber_index(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) % CHAMBERS_PER_MINE
    return min(ram[CHAMBER], CHAMBERS_PER_MINE - 1)


def current_chamber(ram: Memory) -> Chamber:
    if in_endless(ram):
        return endless_chamber(word(ram, RUN_SEED), cleared(ram))
    return MINES[mine_index(ram)].chambers[chamber_index(ram)]


def last_chamber(ram: Memory) -> bool:
    return chamber_index(ram) == CHAMBERS_PER_MINE - 1


def at_borer(ram: Memory) -> bool:
    return not in_endless(ram) and mine_index(ram) == LAST_MINE and last_chamber(ram)


def mine_name(ram: Memory) -> str:
    if in_endless(ram):
        return f"DEPTH {cleared(ram) // CHAMBERS_PER_MINE + 1}"
    return MINES[mine_index(ram)].name
