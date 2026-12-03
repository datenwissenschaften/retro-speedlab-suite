from dataclasses import replace
from functools import cache

from retrospeedlab.games.goose_joust.arenas import ARENAS, LAST_ARENA, Arena
from retrospeedlab.games.goose_joust.codes import CORMORANT, CROW, DRAKE, JACKDAW, PIGEON, WATER
from retrospeedlab.games.shared.endless import level_seed

DIFFICULTY_CAP = 12
LAYOUTS = ARENAS[:LAST_ARENA]
TIERS = (DRAKE, PIGEON, JACKDAW, CROW, CORMORANT)
FIRST_ROSTER, ROSTER_STEP = 5, 2
FIRST_CROWD, CROWD_STEP, MOST_CROWD = 2, 5, 4
FIRST_GAP, GAP_STEP = 150, 6
BREED_COUNT = 3
BREED_BITS = 3


def tier(number: int) -> int:
    return 2 + min(number, DIFFICULTY_CAP) * (len(TIERS) - 2) // DIFFICULTY_CAP


def breed_pool(layout: Arena, number: int) -> tuple[int, ...]:
    pool = TIERS[: tier(number)]
    return tuple(breed for breed in pool if breed != CORMORANT or layout.floor == WATER) or layout.breeds


def roster(number: int) -> int:
    return FIRST_ROSTER + min(number, DIFFICULTY_CAP) // ROSTER_STEP


def crowd(number: int) -> int:
    return min(MOST_CROWD, FIRST_CROWD + min(number, DIFFICULTY_CAP) // CROWD_STEP)


@cache
def endless_arena(seed: int, number: int) -> Arena:
    rolled = level_seed(seed, number)
    layout = LAYOUTS[rolled % len(LAYOUTS)]
    pool = breed_pool(layout, number)
    breeds = tuple(pool[(rolled >> (4 + index * BREED_BITS)) % len(pool)] for index in range(BREED_COUNT))
    gap = FIRST_GAP - min(number, DIFFICULTY_CAP) * GAP_STEP
    return replace(layout, breeds=(*layout.breeds, *breeds), roster=roster(number), crowd=crowd(number), spawn_gap=gap)
