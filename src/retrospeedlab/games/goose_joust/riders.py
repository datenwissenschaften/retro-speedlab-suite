from retrospeedlab.games.goose_joust.codes import DAZED, GONE, HATCHING
from retrospeedlab.games.goose_joust.layout import HERO, RIVAL_SIZE, RIVAL_SLOTS, RIVAL_STATE, RIVAL_TIMER, RIVALS
from retrospeedlab.games.shared.ram import Memory

RIVAL_BASES = tuple(RIVALS + slot * RIVAL_SIZE for slot in range(RIVAL_SLOTS))


def present(ram: Memory) -> list[int]:
    return [base for base in RIVAL_BASES if ram[base + RIVAL_STATE] != GONE]


def riding(ram: Memory) -> list[int]:
    return [base for base in RIVAL_BASES if ram[base + RIVAL_STATE] not in (GONE, HATCHING)]


def bodies(ram: Memory) -> list[int]:
    return [HERO, *riding(ram)]


def daze(ram: bytearray, base: int, frames: int) -> None:
    ram[base + RIVAL_STATE], ram[base + RIVAL_TIMER] = DAZED, frames


def clear_rivals(ram: bytearray) -> None:
    for base in RIVAL_BASES:
        ram[base : base + RIVAL_SIZE] = bytes(RIVAL_SIZE)
