from retrospeedlab.games.embercairn.endless_waves import endless_plan
from retrospeedlab.games.embercairn.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, NIGHT
from retrospeedlab.games.embercairn.nights import NIGHTS
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.shared.ram import Memory, word


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def night_plan(ram: Memory) -> NightPlan:
    if in_endless(ram):
        return endless_plan(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    return NIGHTS[ram[NIGHT]]
