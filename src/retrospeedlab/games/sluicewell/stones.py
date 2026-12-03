from retrospeedlab.games.sluicewell.tuning import COLUMNS

Cell = tuple[int, int]
Shape = tuple[Cell, ...]

TURNS = 4
SHAPES: tuple[tuple[int, Shape], ...] = (
    (3, ((0, 1), (1, 1), (2, 1))),
    (2, ((0, 0), (0, 1), (1, 1))),
    (2, ((0, 0), (1, 0), (0, 1), (1, 1))),
    (3, ((2, 0), (0, 1), (1, 1), (2, 1))),
    (3, ((1, 0), (2, 0), (0, 1), (1, 1))),
    (3, ((1, 0), (0, 1), (1, 1), (2, 1))),
)
STONE_KINDS = len(SHAPES)
KICKS = ((0, 0), (-1, 0), (1, 0), (0, -1))


def turned(size: int, cells: Shape) -> Shape:
    return tuple(sorted((size - 1 - y, x) for x, y in cells))


def rotations(size: int, cells: Shape) -> tuple[Shape, ...]:
    found = [tuple(sorted(cells))]
    for _ in range(TURNS - 1):
        found.append(turned(size, found[-1]))
    return tuple(found)


ROTATIONS = tuple(rotations(size, cells) for size, cells in SHAPES)


def stone_cells(kind: int, turn: int) -> Shape:
    return ROTATIONS[kind][turn % TURNS]


def spawn_column(kind: int) -> int:
    return (COLUMNS - SHAPES[kind][0]) // 2


def spawn_row(kind: int) -> int:
    return -min(y for _, y in ROTATIONS[kind][0])
