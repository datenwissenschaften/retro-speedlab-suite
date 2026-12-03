from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace

from retrospeedlab.games.cinderhook.codes import EMPTY, FRAYED, LANTERN, NAILS, RING, SOLID
from retrospeedlab.games.cinderhook.layout import SPOOL_BYTES, STRAIN_SLOTS
from retrospeedlab.games.cinderhook.tuning import HERO_HALF_HEIGHT, ROWS, TILE

HALF = TILE // 2
START_COLUMN = 2
GOAL_MARGIN = 14
LIT_BITS = 16


@dataclass(slots=True, frozen=True)
class Block:
    x: int
    y: int
    width: int
    height: int


@dataclass(slots=True, frozen=True)
class Nails:
    x: int
    y: int
    width: int


@dataclass(slots=True, frozen=True)
class Anchor:
    x: int
    y: int
    kind: int
    sway_x: int
    sway_y: int
    period: int


@dataclass(slots=True, frozen=True)
class Drip:
    x: int
    y: int
    bottom: int
    period: int
    phase: int


@dataclass(slots=True, frozen=True)
class Stream:
    x: int
    y: int
    width: int
    bottom: int
    period: int
    phase: int


@dataclass(slots=True, frozen=True)
class Vent:
    x: int
    y: int
    width: int
    bottom: int


@dataclass(slots=True, frozen=True)
class Spool:
    x: int
    y: int


@dataclass(slots=True, frozen=True)
class Brazier:
    x: int
    y: int


Feature = Block | Nails | Anchor | Drip | Stream | Vent | Spool | Brazier


@dataclass(slots=True, frozen=True)
class Piece:
    width: int
    features: tuple[Feature, ...]


@dataclass(slots=True, frozen=True)
class Course:
    name: str
    hint: str
    columns: int
    tiles: bytes
    anchors: tuple[Anchor, ...]
    anchor_xs: tuple[int, ...]
    drips: tuple[Drip, ...]
    streams: tuple[Stream, ...]
    vents: tuple[Vent, ...]
    spools: tuple[Spool, ...]
    braziers: tuple[Brazier, ...]
    start: tuple[int, int]
    pieces: tuple[Piece, ...]

    @property
    def goal_x(self) -> int:
        return (self.columns - GOAL_MARGIN) * TILE

    def nearby(self, x: int, reach: int) -> range:
        return range(bisect_left(self.anchor_xs, x - reach), bisect_right(self.anchor_xs, x + reach))


def roof(width: int, top: int, *extras: Feature) -> Piece:
    return Piece(width, (Block(0, top, width, ROWS - top), *extras))


def gap(width: int, *extras: Feature) -> Piece:
    return Piece(width, extras)


def ring(x: int, y: int) -> Anchor:
    return Anchor(x, y, RING, 0, 0, 1)


def frayed(x: int, y: int) -> Anchor:
    return Anchor(x, y, FRAYED, 0, 0, 1)


def lantern(x: int, y: int, sway: tuple[int, int], period: int) -> Anchor:
    return Anchor(x, y, LANTERN, sway[0], sway[1], period)


def fill(grid: bytearray, block: Block, code: int, only_empty: bool) -> None:
    for column in range(block.x, block.x + block.width):
        for row in range(max(0, block.y), min(ROWS, block.y + block.height)):
            cell = column * ROWS + row
            if not only_empty or grid[cell] == EMPTY:
                grid[cell] = code


def placed(pieces: tuple[Piece, ...]) -> tuple[list[Feature], int]:
    features: list[Feature] = []
    offset = 0
    for piece in pieces:
        features.extend(replace(feature, x=feature.x + offset) for feature in piece.features)
        offset += piece.width
    return features, offset


def top_row(tiles: bytes, column: int) -> int:
    rows = tiles[column * ROWS : (column + 1) * ROWS]
    return next(row for row, code in enumerate(rows) if code == SOLID)


def course(name: str, hint: str, pieces: tuple[Piece, ...]) -> Course:
    features, columns = placed(pieces)
    grid = bytearray(columns * ROWS)
    for feature in features:
        if isinstance(feature, Block):
            fill(grid, feature, SOLID, False)
    for feature in features:
        if isinstance(feature, Nails):
            fill(grid, Block(feature.x, feature.y, feature.width, 1), NAILS, True)
    tiles = bytes(grid)
    anchors = tuple(sorted((each for each in features if isinstance(each, Anchor)), key=lambda each: each.x))
    start_y = top_row(tiles, START_COLUMN) * TILE - HERO_HALF_HEIGHT
    return Course(
        name,
        hint,
        columns,
        tiles,
        anchors,
        tuple(anchor.x * TILE + HALF for anchor in anchors),
        tuple(each for each in features if isinstance(each, Drip)),
        tuple(each for each in features if isinstance(each, Stream)),
        tuple(each for each in features if isinstance(each, Vent)),
        tuple(each for each in features if isinstance(each, Spool)),
        tuple(sorted((each for each in features if isinstance(each, Brazier)), key=lambda each: each.x)),
        (START_COLUMN * TILE + HALF, start_y),
        pieces,
    )


def flipped(feature: Feature, width: int) -> Feature:
    if isinstance(feature, Block | Nails | Stream | Vent):
        return replace(feature, x=width - feature.x - feature.width)
    if isinstance(feature, Anchor):
        return replace(feature, x=width - 1 - feature.x, sway_x=-feature.sway_x)
    return replace(feature, x=width - 1 - feature.x)


def ground_of(piece: Piece) -> Block | None:
    if not piece.features:
        return None
    ground = piece.features[0]
    if not isinstance(ground, Block) or (ground.x, ground.width, ground.y + ground.height) != (0, piece.width, ROWS):
        return None
    return ground


def mirrored(piece: Piece) -> Piece:
    if ground_of(piece) is not None:
        return piece
    return Piece(piece.width, tuple(flipped(feature, piece.width) for feature in piece.features))


def encored(opening: Course, start: int) -> Course:
    return course(opening.name, opening.hint, opening.pieces[:-1] + tuple(map(mirrored, opening.pieces[start:])))


def check_course(course: Course) -> Course:
    if len(course.anchors) > STRAIN_SLOTS:
        raise ValueError(f"{course.name} has {len(course.anchors)} anchors, more than {STRAIN_SLOTS}")
    if len(course.spools) > SPOOL_BYTES * 8:
        raise ValueError(f"{course.name} has {len(course.spools)} spools, more than {SPOOL_BYTES * 8}")
    if len(course.braziers) > LIT_BITS:
        raise ValueError(f"{course.name} has {len(course.braziers)} braziers, more than {LIT_BITS}")
    return course
