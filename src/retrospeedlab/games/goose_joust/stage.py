from retrospeedlab.games.goose_joust.arenas import ARENAS, LAST_ARENA, Arena
from retrospeedlab.games.goose_joust.endless_arenas import endless_arena
from retrospeedlab.games.goose_joust.layout import ARENA, ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED
from retrospeedlab.games.shared.ram import Memory, word


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def current_arena(ram: Memory) -> Arena:
    if in_endless(ram):
        return endless_arena(word(ram, ENDLESS_SEED), cleared(ram))
    return ARENAS[min(ram[ARENA], LAST_ARENA)]
