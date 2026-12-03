from retrospeedlab.games.scarabogey.course import GARDENS
from retrospeedlab.games.scarabogey.endless_holes import endless_hole
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, GARDEN, HOLE
from retrospeedlab.games.shared.ram import Memory, word

LAST_GARDEN = len(GARDENS) - 1


def hole_of(ram: Memory) -> Hole:
    if ram[ENDLESS]:
        return endless_hole(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    holes = GARDENS[min(ram[GARDEN], LAST_GARDEN)].holes
    return holes[min(ram[HOLE], len(holes) - 1)]


def hole_number(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED) if ram[ENDLESS] else ram[GARDEN]


def card_index(ram: Memory) -> int:
    return sum(len(garden.holes) for garden in GARDENS[: ram[GARDEN]]) + ram[HOLE]


def last_hole_of_garden(ram: Memory) -> bool:
    return ram[HOLE] + 1 >= len(GARDENS[min(ram[GARDEN], LAST_GARDEN)].holes)
