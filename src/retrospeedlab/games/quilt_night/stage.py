from functools import lru_cache

from retrospeedlab.games.quilt_night.endless_quilts import endless_quilt
from retrospeedlab.games.quilt_night.layout import CLEARED, ENDLESS, LEVEL, RUN_SEED
from retrospeedlab.games.quilt_night.quilt import Quilt
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN, LAST_QUILT
from retrospeedlab.games.quilt_night.tuning import CELLS, PERCENT
from retrospeedlab.games.shared.ram import Memory, word

GENERATED_KEPT = 8


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def quilt_index(ram: Memory) -> int:
    return min(ram[LEVEL], LAST_QUILT)


def at_finale(ram: Memory) -> bool:
    return not in_endless(ram) and quilt_index(ram) == LAST_QUILT


@lru_cache(maxsize=GENERATED_KEPT)
def generated(seed: int, number: int) -> Quilt:
    return endless_quilt(seed, number)


def current_quilt(ram: Memory) -> Quilt:
    if in_endless(ram):
        return generated(word(ram, RUN_SEED), cleared(ram))
    return CAMPAIGN[quilt_index(ram)]


def quilt_number(ram: Memory) -> int:
    return cleared(ram) if in_endless(ram) else ram[LEVEL]


def goal_cells(quilt: Quilt) -> int:
    return (quilt.goal * CELLS + PERCENT - 1) // PERCENT


def quilt_label(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS {cleared(ram) + 1}"
    return f"QUILT {quilt_index(ram) + 1}"
