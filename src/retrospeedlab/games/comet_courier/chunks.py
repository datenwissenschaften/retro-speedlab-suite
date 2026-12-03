from dataclasses import dataclass

from retrospeedlab.games.comet_courier.maps import ROADS, UNMARKED, Segment, StageMap
from retrospeedlab.games.comet_courier.stages import FOE_KINDS
from retrospeedlab.games.comet_courier.tuning import ROWS

FLOOR_ROWS = (ROWS - 2, ROWS - 1)
CLEARANCE_ROWS = (ROWS - 5, ROWS - 4, ROWS - 3)
FLOOR_TILES = frozenset("#X=")
OPEN_TILES = frozenset(".*")
GEM_TILE = "*"
ROCK_TILE = "R"
ROAD_STAGES = ROADS
SET_PIECES = frozenset({"sky-cables-01", "sky-cables-08", "storm-spire-10"})


@dataclass(slots=True, frozen=True)
class Chunk:
    name: str
    tier: int
    rows: Segment
    foes: int
    gems: int
    rocks: int


def walkable(rows: Segment, column: int) -> bool:
    floored = all(rows[row][column] in FLOOR_TILES for row in FLOOR_ROWS)
    return floored and all(rows[row][column] in OPEN_TILES for row in CLEARANCE_ROWS)


def runs(segments: tuple[Segment, ...]) -> list[list[int]]:
    groups = [[0]]
    for index in range(1, len(segments)):
        if walkable(segments[index - 1], -1) and walkable(segments[index], 0):
            groups.append([])
        groups[-1].append(index)
    return groups


def chunk_of(tier: int, stage: StageMap, group: list[int]) -> Chunk:
    rows = tuple("".join(stage.segments[index][row] for index in group).translate(UNMARKED) for row in range(ROWS))
    text = "".join(rows)
    foes = sum(text.count(kind) for kind in FOE_KINDS)
    name = f"{stage.name.lower().replace(' ', '-')}-{group[0] + 1:02d}"
    return Chunk(name, tier, rows, foes, text.count(GEM_TILE), text.count(ROCK_TILE))


def road_chunks() -> tuple[Chunk, ...]:
    found = [chunk_of(tier, stage, group) for tier, stage in enumerate(ROAD_STAGES) for group in runs(stage.segments)]
    return tuple(
        chunk
        for chunk in found
        if chunk.name not in SET_PIECES and walkable(chunk.rows, 0) and walkable(chunk.rows, -1)
    )


CHUNKS = road_chunks()
