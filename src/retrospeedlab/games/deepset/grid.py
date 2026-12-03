from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from retrospeedlab.games.deepset.chambers import CHAMBERS
from retrospeedlab.games.deepset.codes import (
    CRUMBLE,
    EMPTY,
    HAZARDS,
    LANTERN,
    LEDGE,
    PUFF,
    SLAG,
    SPIKES,
    SPITTER,
    STONE,
)
from retrospeedlab.games.deepset.layout import CRUMBLED_BYTES, FOE_SLOTS, LANTERN_BYTES, PAVED_BYTES
from retrospeedlab.games.deepset.plans import DepthPlan
from retrospeedlab.games.deepset.tuning import COLUMNS, FOE_BOX, HERO_WIDTH, PUFF_SWAY, SCREEN_WIDTH, TILE

TILE_CODES = {"#": STONE, ".": EMPTY, "^": SPIKES, "~": SLAG, "%": CRUMBLE, "-": LEDGE, "L": LANTERN}
AIR_MARK, GROUND_MARK, SPITTER_MARK, HAZARD_MARK = "a", "g", "w", "h"
FOE_MARKS = frozenset({AIR_MARK, GROUND_MARK, SPITTER_MARK})
FLOORS = frozenset({STONE, LEDGE, CRUMBLE})
OPEN = frozenset({EMPTY, LANTERN})
MIRRORED = "~"
PHASE_STEP = 37
SPAWN = ((SCREEN_WIDTH - HERO_WIDTH) // 2, 4)


@dataclass(slots=True, frozen=True)
class Foe:
    kind: int
    x: int
    y: int
    low: int
    high: int
    phase: int
    flipped: bool


@dataclass(slots=True, frozen=True)
class Depth:
    name: str
    tiles: bytes
    rows: int
    foes: tuple[Foe, ...]
    hazards: dict[int, int]
    crumbles: dict[int, int]
    lanterns: tuple[tuple[int, int], ...]
    foe_ys: tuple[int, ...]

    @property
    def height(self) -> int:
        return self.rows * TILE

    def nearby(self, y: int, reach: int) -> range:
        return range(bisect_left(self.foe_ys, y - reach), bisect_right(self.foe_ys, y + reach))

    def code(self, column: int, row: int) -> int:
        if column < 0 or column >= COLUMNS:
            return STONE
        if row < 0 or row >= self.rows:
            return EMPTY
        return self.tiles[row * COLUMNS + column]


def chamber_rows(name: str) -> tuple[str, ...]:
    mirrored = name.endswith(MIRRORED)
    rows = CHAMBERS[name.removesuffix(MIRRORED)]
    for row in rows:
        if len(row) != COLUMNS:
            raise ValueError(f"Chamber {name} has a row of {len(row)} columns: {row!r}")
    return tuple(row[::-1] for row in rows) if mirrored else rows


def tile_code(mark: str, hazard: int) -> int:
    if mark == HAZARD_MARK:
        return hazard
    if mark in FOE_MARKS:
        return EMPTY
    return TILE_CODES[mark]


def run_span(open_at: list[bool], column: int) -> tuple[int, int]:
    low, high = column, column
    while low > 0 and open_at[low - 1]:
        low -= 1
    while high < COLUMNS - 1 and open_at[high + 1]:
        high += 1
    return low, high


def ground_foe(kind: int, tiles: list[int], row: int, column: int, phase: int) -> Foe:
    below = (row + 1) * COLUMNS
    walkable = [tiles[below + each] in FLOORS and tiles[row * COLUMNS + each] in OPEN for each in range(COLUMNS)]
    low, high = run_span(walkable, column)
    y = (row + 1) * TILE - FOE_BOX
    return Foe(kind, column * TILE - 1, y, low * TILE, (high + 1) * TILE - FOE_BOX, phase, False)


def air_foe(kind: int, tiles: list[int], row: int, column: int, phase: int) -> Foe:
    x, y = column * TILE - 1, row * TILE
    if kind == PUFF:
        return Foe(kind, x, y, x - PUFF_SWAY, x + PUFF_SWAY, phase, False)
    lanes = [all(tiles[(row + dy) * COLUMNS + each] in OPEN for dy in (0, 1)) for each in range(COLUMNS)]
    low, high = run_span(lanes, column)
    return Foe(kind, x, y, low * TILE, (high + 1) * TILE - FOE_BOX, phase, False)


def spitter(tiles: list[int], row: int, column: int, phase: int) -> Foe:
    x, y = column * TILE - 1, row * TILE - 1
    flipped = column + 1 < COLUMNS and tiles[row * COLUMNS + column + 1] == STONE
    return Foe(SPITTER, x, y, x, x, phase, flipped)


def place_foes(plan: DepthPlan, marks: list[tuple[str, int, int]], tiles: list[int]) -> tuple[Foe, ...]:
    foes: list[Foe] = []
    air, ground = 0, 0
    for mark, row, column in sorted(marks, key=lambda mark: mark[1]):
        phase = len(foes) * PHASE_STEP
        if mark == SPITTER_MARK:
            foes.append(spitter(tiles, row, column, phase))
        elif mark == GROUND_MARK:
            foes.append(ground_foe(plan.ground[ground % len(plan.ground)], tiles, row, column, phase))
            ground += 1
        else:
            foes.append(air_foe(plan.air[air % len(plan.air)], tiles, row, column, phase))
            air += 1
    if len(foes) > FOE_SLOTS:
        raise ValueError(f"{plan.name} has {len(foes)} foes, more than {FOE_SLOTS} slots")
    return tuple(sorted(foes, key=lambda foe: foe.y))


def indexed(tiles: list[int], codes: frozenset[int], limit: int, name: str) -> dict[int, int]:
    cells = [cell for cell, code in enumerate(tiles) if code in codes]
    if len(cells) > limit:
        raise ValueError(f"{name} has {len(cells)} cells of {sorted(codes)}, more than {limit}")
    return {cell: index for index, cell in enumerate(cells)}


def build_depth(plan: DepthPlan) -> Depth:
    rows = [row for name in plan.chambers for row in chamber_rows(name)]
    tiles = [tile_code(mark, plan.hazard) for row in rows for mark in row]
    marks = [(mark, y, x) for y, row in enumerate(rows) for x, mark in enumerate(row) if mark in FOE_MARKS]
    lanterns = tuple(
        (x * TILE + TILE // 2, y * TILE + TILE // 2)
        for y, row in enumerate(rows)
        for x, mark in enumerate(row)
        if mark == "L"
    )
    if len(lanterns) > LANTERN_BYTES * 8:
        raise ValueError(f"{plan.name} has {len(lanterns)} lanterns, more than {LANTERN_BYTES * 8}")
    foes = place_foes(plan, marks, tiles)
    return Depth(
        plan.name,
        bytes(tiles),
        len(rows),
        foes,
        indexed(tiles, HAZARDS, PAVED_BYTES * 8, plan.name),
        indexed(tiles, frozenset({CRUMBLE}), CRUMBLED_BYTES * 8, plan.name),
        lanterns,
        tuple(sorted(foe.y for foe in foes)),
    )
