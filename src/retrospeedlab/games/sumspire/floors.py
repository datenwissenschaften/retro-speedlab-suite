from dataclasses import dataclass

from retrospeedlab.games.sumspire.codes import MINION
from retrospeedlab.games.sumspire.layout import CRUMBLE_BYTES, FOE_SLOTS
from retrospeedlab.games.sumspire.plans import FloorPlan, TowerPlan
from retrospeedlab.games.sumspire.towers import TOWER_PLANS
from retrospeedlab.games.sumspire.tuning import COLUMNS, ROWS

EMPTY, SOLID, LEDGE, SPIKE, SPRING, CRUMBLE = range(6)
TILE_KINDS = {".": EMPTY, "#": SOLID, "=": LEDGE, "^": SPIKE, "s": SPRING, "x": CRUMBLE}
MARKERS = "PDKM"
CRUMBLE_LIMIT = CRUMBLE_BYTES * 8

Spot = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Floor:
    label: str
    rows: tuple[str, ...]
    kinds: bytes
    start: Spot
    door: Spot | None
    king: Spot | None
    spawns: tuple[Spot, ...]
    foes: tuple[tuple[int, int, int, int], ...]
    crumbles: dict[int, int]


@dataclass(slots=True, frozen=True)
class Tower:
    name: str
    tagline: str
    theme: int
    start_power: int
    growth: tuple[int, int]
    floors: tuple[Floor, ...]


def spots(rows: tuple[str, ...], marker: str) -> list[Spot]:
    return [(column, row) for row, line in enumerate(rows) for column, char in enumerate(line) if char == marker]


def single(rows: tuple[str, ...], marker: str, label: str) -> Spot | None:
    found = spots(rows, marker)
    if len(found) > 1:
        raise ValueError(f"{label} has {len(found)} {marker!r} markers, not at most one")
    return found[0] if found else None


def kind_of(char: str, plan: FloorPlan, label: str) -> int:
    if char in TILE_KINDS:
        return TILE_KINDS[char]
    if char in MARKERS or char in plan.foes:
        return EMPTY
    raise ValueError(f"{label} uses the unknown tile {char!r}")


def foes_of(plan: FloorPlan, label: str) -> tuple[tuple[int, int, int, int], ...]:
    found = [
        (*plan.foes[char], column, row)
        for row, line in enumerate(plan.rows)
        for column, char in enumerate(line)
        if char in plan.foes
    ]
    if len(found) != len(plan.foes) or len(found) > FOE_SLOTS:
        raise ValueError(f"{label} must place each of its {len(plan.foes)} foes once, within {FOE_SLOTS} slots")
    return tuple((kind, column, row, value) for kind, value, column, row in found)


def checked_rows(plan: FloorPlan, label: str) -> tuple[str, ...]:
    if len(plan.rows) != ROWS or any(len(row) != COLUMNS for row in plan.rows):
        raise ValueError(f"{label} must be {ROWS} rows of {COLUMNS} tiles")
    edges = plan.rows[0] + plan.rows[-1] + "".join(row[0] + row[-1] for row in plan.rows)
    if set(edges) != {"#"}:
        raise ValueError(f"{label} must be walled in on every side")
    return plan.rows


def parsed_floor(plan: FloorPlan, label: str) -> Floor:
    rows = checked_rows(plan, label)
    start, door, king = single(rows, "P", label), single(rows, "D", label), single(rows, "K", label)
    if start is None or (door is None) == (king is None):
        raise ValueError(f"{label} needs a start and exactly one of a door or a king")
    crumbles = spots(rows, "x")
    if len(crumbles) > CRUMBLE_LIMIT:
        raise ValueError(f"{label} has {len(crumbles)} crumbling tiles, more than {CRUMBLE_LIMIT}")
    foes = foes_of(plan, label)
    if any(kind == MINION for kind, _, _, _ in foes):
        raise ValueError(f"{label} places a minion; only the king's spawns bring them")
    return Floor(
        label=label,
        rows=rows,
        kinds=bytes(kind_of(char, plan, label) for line in rows for char in line),
        start=start,
        door=door,
        king=king,
        spawns=tuple(spots(rows, "M")),
        foes=foes,
        crumbles={row * COLUMNS + column: index for index, (column, row) in enumerate(crumbles)},
    )


def parsed_tower(number: int, plan: TowerPlan) -> Tower:
    floors = tuple(parsed_floor(floor, f"{plan.name} floor {index + 1}") for index, floor in enumerate(plan.floors))
    if any(floor.king is not None for floor in floors[:-1]):
        raise ValueError(f"Tower {number + 1} has a king before its last floor")
    return Tower(plan.name, plan.tagline, plan.theme, plan.start_power, plan.growth, floors)


TOWERS = tuple(parsed_tower(number, plan) for number, plan in enumerate(TOWER_PLANS))
LAST_TOWER = len(TOWERS) - 1
