from dataclasses import dataclass

from retrospeedlab.games.comet_courier.codes import DRONE, ORB_FOE, TURRET, WALKER
from retrospeedlab.games.comet_courier.layout import ENEMY_SLOTS, FLAG_BYTES
from retrospeedlab.games.comet_courier.maps import STAGE_MAPS, StageMap
from retrospeedlab.games.comet_courier.tuning import ROWS, TILE

EMPTY, SOLID, SPIKE, SPRING, ROCK = range(5)
TILE_KINDS = {".": EMPTY, "#": SOLID, "X": SOLID, "=": SOLID, "^": SPIKE, "s": SPRING, "R": ROCK}
FOE_KINDS = {"w": WALKER, "h": DRONE, "o": ORB_FOE, "t": TURRET}
MARKERS = "PCMB*"
FLAG_LIMIT = FLAG_BYTES * 8

Spot = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Stage:
    name: str
    tagline: str
    theme: int
    rows: tuple[str, ...]
    width: int
    kinds: bytes
    start: Spot
    checkpoint: Spot | None
    goal: Spot | None
    boss: Spot | None
    foes: tuple[tuple[int, int, int], ...]
    gems: dict[int, int]
    rocks: dict[int, int]


def joined(stage_map: StageMap) -> tuple[str, ...]:
    for segment in stage_map.segments:
        if len(segment) != ROWS or len({len(row) for row in segment}) != 1:
            raise ValueError(f"{stage_map.name} has a segment that is not {ROWS} even rows")
    return tuple("".join(segment[row] for segment in stage_map.segments) for row in range(ROWS))


def cells(rows: tuple[str, ...]) -> list[tuple[int, int, str]]:
    return [(column, row, char) for row, line in enumerate(rows) for column, char in enumerate(line)]


def spots(rows: tuple[str, ...], marker: str) -> list[Spot]:
    return [(column, row) for column, row, char in cells(rows) if char == marker]


def single(rows: tuple[str, ...], marker: str, name: str) -> Spot | None:
    found = spots(rows, marker)
    if len(found) > 1:
        raise ValueError(f"{name} has {len(found)} {marker!r} markers, not at most one")
    return found[0] if found else None


def flagged(rows: tuple[str, ...], marker: str, name: str) -> dict[int, int]:
    width = len(rows[0])
    found = spots(rows, marker)
    if len(found) > FLAG_LIMIT:
        raise ValueError(f"{name} has {len(found)} {marker!r} tiles, more than {FLAG_LIMIT}")
    return {row * width + column: index for index, (column, row) in enumerate(found)}


def foes_of(rows: tuple[str, ...], name: str) -> tuple[tuple[int, int, int], ...]:
    found = [(FOE_KINDS[char], column, row) for column, row, char in cells(rows) if char in FOE_KINDS]
    if len(found) > ENEMY_SLOTS:
        raise ValueError(f"{name} has {len(found)} foes, more than {ENEMY_SLOTS}")
    return tuple((kind, column * TILE, row * TILE) for kind, column, row in found)


def kind_of(char: str, name: str) -> int:
    if char in TILE_KINDS:
        return TILE_KINDS[char]
    if char in FOE_KINDS or char in MARKERS:
        return EMPTY
    raise ValueError(f"{name} uses the unknown tile {char!r}")


def parsed(stage_map: StageMap) -> Stage:
    rows, name = joined(stage_map), stage_map.name
    start = single(rows, "P", name)
    if start is None:
        raise ValueError(f"{name} has no start marker 'P'")
    return Stage(
        name=name,
        tagline=stage_map.tagline,
        theme=stage_map.theme,
        rows=rows,
        width=len(rows[0]),
        kinds=bytes(kind_of(char, name) for line in rows for char in line),
        start=start,
        checkpoint=single(rows, "C", name),
        goal=single(rows, "M", name),
        boss=single(rows, "B", name),
        foes=foes_of(rows, name),
        gems=flagged(rows, "*", name),
        rocks=flagged(rows, "R", name),
    )


STAGES = tuple(parsed(stage_map) for stage_map in STAGE_MAPS)
BOSS_LEVEL = len(STAGES) - 1
