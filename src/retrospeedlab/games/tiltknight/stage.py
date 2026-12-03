from dataclasses import dataclass
from functools import cache, lru_cache

from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.tiltknight.board import Cells, Table, compile_cells
from retrospeedlab.games.tiltknight.endless_tables import endless_table
from retrospeedlab.games.tiltknight.layout import CLEARED, ENDLESS, FLOOR, RUN_SEED
from retrospeedlab.games.tiltknight.tables import BELFRY_FLOOR, TABLES

PLAYFIELD_CACHE = 64
FULL_BYTE = 0xFF


@dataclass(slots=True, frozen=True)
class Playfield:
    table: Table
    cells: Cells
    targets: int

    @property
    def full(self) -> int:
        return (1 << self.targets) - 1 & FULL_BYTE


def built(table: Table) -> Playfield:
    return Playfield(table, compile_cells(table), table.targets())


@cache
def campaign_playfield(index: int) -> Playfield:
    return built(TABLES[index])


@lru_cache(maxsize=PLAYFIELD_CACHE)
def endless_playfield(seed: int, number: int) -> Playfield:
    return built(endless_table(seed, number))


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def floor_index(ram: Memory) -> int:
    return min(ram[FLOOR], BELFRY_FLOOR)


def at_belfry(ram: Memory) -> bool:
    return not in_endless(ram) and ram[FLOOR] >= BELFRY_FLOOR


def current_playfield(ram: Memory) -> Playfield:
    if in_endless(ram):
        return endless_playfield(word(ram, RUN_SEED), cleared(ram))
    return campaign_playfield(floor_index(ram))


def current_table(ram: Memory) -> Table:
    return current_playfield(ram).table


def floor_name(ram: Memory) -> str:
    if in_endless(ram):
        return f"FLOOR {cleared(ram) + 1}"
    return TABLES[floor_index(ram)].name
