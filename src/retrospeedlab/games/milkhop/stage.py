from functools import lru_cache

from retrospeedlab.games.milkhop.districts import CAMPAIGN, FINALE_DISTRICT, FINALE_NAME
from retrospeedlab.games.milkhop.endless_districts import endless_district
from retrospeedlab.games.milkhop.lanes import District
from retrospeedlab.games.milkhop.layout import CLEARED, DELIVERED_COUNT, DISTRICT, ENDLESS, RUN_SEED
from retrospeedlab.games.milkhop.tuning import NORTH_QUAY, SOUTH_QUAY
from retrospeedlab.games.shared.ram import Memory, word

GENERATED_KEPT = 8


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def district_index(ram: Memory) -> int:
    return min(ram[DISTRICT], FINALE_DISTRICT)


def at_finale(ram: Memory) -> bool:
    return not in_endless(ram) and district_index(ram) == FINALE_DISTRICT


@lru_cache(maxsize=GENERATED_KEPT)
def generated(seed: int, number: int) -> District:
    return endless_district(seed, number)


def current_district(ram: Memory) -> District:
    if in_endless(ram):
        return generated(word(ram, RUN_SEED), cleared(ram))
    return CAMPAIGN[district_index(ram)]


def quota(ram: Memory) -> int:
    return len(current_district(ram).orders)


def delivered(ram: Memory) -> int:
    return min(ram[DELIVERED_COUNT], quota(ram))


def order_row(ram: Memory) -> int:
    return NORTH_QUAY if delivered(ram) % 2 == 0 else SOUTH_QUAY


def order_column(ram: Memory) -> int:
    orders = current_district(ram).orders
    return orders[min(delivered(ram), len(orders) - 1)]


def district_name(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS STREET {cleared(ram) + 1}"
    return FINALE_NAME if at_finale(ram) else current_district(ram).name
