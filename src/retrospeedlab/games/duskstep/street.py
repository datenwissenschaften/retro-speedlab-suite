from dataclasses import dataclass

from retrospeedlab.games.duskstep.tuning import BAND_ROWS, SEGMENT_COLUMNS


def rows(*numbers: int) -> int:
    return sum(1 << number for number in numbers)


FLOOR_ROW = BAND_ROWS - 1
SAFE_START = "__"


@dataclass(slots=True, frozen=True)
class Column:
    code: str
    solid: int
    ledge: int
    spike: int
    rail: bool


CODES = {
    "_": Column("_", rows(5), 0, 0, False),
    ".": Column(".", 0, 0, 0, False),
    "1": Column("1", rows(4, 5), 0, 0, False),
    "2": Column("2", rows(3, 4, 5), 0, 0, False),
    "3": Column("3", rows(2, 3, 4, 5), 0, 0, False),
    "4": Column("4", rows(0, 1, 2, 3, 4, 5), 0, 0, False),
    "^": Column("^", rows(5), 0, rows(4), False),
    "n": Column("n", rows(0, 1, 2, 3, 5), 0, 0, False),
    "-": Column("-", 0, rows(3), 0, False),
    "=": Column("=", rows(5), rows(3), 0, False),
    "#": Column("#", 0, rows(2), 0, False),
    ">": Column(">", rows(5), 0, 0, True),
}
FLOOR = CODES["_"]


@dataclass(slots=True, frozen=True)
class Segment:
    name: str
    layers: tuple[tuple[Column, ...], tuple[Column, ...]]
    tier: int


@dataclass(slots=True, frozen=True)
class Route:
    name: str
    segments: tuple[Segment, ...]
    magpie: tuple[int, ...]


def columns(pattern: str) -> tuple[Column, ...]:
    if len(pattern) != SEGMENT_COLUMNS:
        raise ValueError(f"A segment layer spans {SEGMENT_COLUMNS} columns, not {len(pattern)}: {pattern!r}")
    unknown = set(pattern) - set(CODES)
    if unknown:
        raise ValueError(f"Unknown street codes {sorted(unknown)} in {pattern!r}")
    if not pattern.startswith(SAFE_START):
        raise ValueError(f"A segment layer starts on flat ground: {pattern!r}")
    return tuple(CODES[code] for code in pattern)


def segment(name: str, noon: str, midnight: str, tier: int) -> Segment:
    return Segment(name, (columns(noon), columns(midnight)), tier)


def mirrored(original: Segment) -> Segment:
    noon, midnight = original.layers
    return Segment(f"{original.name} mirrored", (midnight, noon), original.tier)


def pattern(layer: tuple[Column, ...]) -> str:
    return "".join(column.code for column in layer)
