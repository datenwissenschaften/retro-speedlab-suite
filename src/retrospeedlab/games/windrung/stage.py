from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.endless_courses import endless_course
from retrospeedlab.games.windrung.layout import CLEARED, DELIVERY, ENDLESS, RUN_SEED, SKY
from retrospeedlab.games.windrung.skies import LAST_SKY, SKIES
from retrospeedlab.games.windrung.tuning import DELIVERIES_PER_SKY


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def sky_index(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) // DELIVERIES_PER_SKY % len(SKIES)
    return min(ram[SKY], LAST_SKY)


def delivery_index(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) % DELIVERIES_PER_SKY
    return min(ram[DELIVERY], DELIVERIES_PER_SKY - 1)


def current_course(ram: Memory) -> Course:
    if in_endless(ram):
        return endless_course(word(ram, RUN_SEED), cleared(ram))
    return SKIES[sky_index(ram)].courses[delivery_index(ram)]


def last_delivery(ram: Memory) -> bool:
    return delivery_index(ram) == DELIVERIES_PER_SKY - 1


def at_storm_eye(ram: Memory) -> bool:
    return not in_endless(ram) and sky_index(ram) == LAST_SKY and last_delivery(ram)


def sky_name(ram: Memory) -> str:
    if in_endless(ram):
        return f"OPEN SKY {cleared(ram) // DELIVERIES_PER_SKY + 1}"
    return SKIES[sky_index(ram)].name
