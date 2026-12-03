from dataclasses import dataclass

from retrospeedlab.games.tiltknight.codes import BUMPER, GATE, SLING, TARGET, WALL
from retrospeedlab.games.tiltknight.geometry import Point, Segment, Shape, Solid, chain, mirrored
from retrospeedlab.games.tiltknight.tuning import CELL, FIELD_MIDDLE, GRID_COLUMNS, GRID_ROWS, SUB

Box = tuple[int, int, int, int]
Cells = tuple[tuple[Solid, ...], ...]
SENSOR_SIDE, SENSOR_DEPTH = 8, 12

ARC = ((176, 18), (192, 21), (204, 28), (210, 38), (212, 50))
OUTER = chain(((44, 236), (44, 42), (62, 18), *ARC, (212, 236)), WALL)
LANE_WALL = Segment((200, 236), (200, 70), WALL, 0)
LEFT_SIDE = (
    Segment((44, 182), (85, 205), WALL, 0),
    Segment((60, 150), (60, 174), WALL, 0),
    Segment((60, 174), (78, 186), WALL, 0),
    Segment((60, 150), (78, 186), SLING, 0),
)
BASE: tuple[Shape, ...] = (
    *OUTER,
    LANE_WALL,
    *LEFT_SIDE,
    *(mirrored(shape, FIELD_MIDDLE) for shape in LEFT_SIDE),
)


@dataclass(slots=True, frozen=True)
class Ramp:
    walls: tuple[Segment, ...]
    gate: Segment
    sensor: Box


@dataclass(slots=True, frozen=True)
class Table:
    name: str
    shapes: tuple[Shape, ...]
    ramp: Ramp | None
    tier: int

    def every_shape(self) -> tuple[Shape, ...]:
        ramp = () if self.ramp is None else (*self.ramp.walls, self.ramp.gate)
        return (*BASE, *self.shapes, *ramp)

    def count(self, kind: int) -> int:
        return sum(1 for shape in self.shapes if shape.kind == kind)

    def targets(self) -> int:
        return self.count(TARGET)

    def shields(self) -> tuple[Segment, ...]:
        return tuple(shape for shape in self.shapes if isinstance(shape, Segment) and shape.kind == TARGET)

    def bumpers(self) -> int:
        return self.count(BUMPER)


def ramp_between(mouth: tuple[Point, Point], back: tuple[Point, Point]) -> Ramp:
    walls = (Segment(mouth[0], back[0], WALL, 0), Segment(mouth[1], back[1], WALL, 0), Segment(*back, WALL, 0))
    x, y = (back[0][0] + back[1][0]) // 2, (back[0][1] + back[1][1]) // 2
    return Ramp(walls, Segment(*mouth, GATE, 0), (x - SENSOR_SIDE, y - SENSOR_SIDE, x + SENSOR_SIDE, y + SENSOR_DEPTH))


LEFT_RAMP = ramp_between(((71, 98), (85, 90)), ((55, 66), (69, 58)))
CENTER_RAMP = ramp_between(((114, 74), (130, 74)), ((114, 34), (130, 34)))
RIGHT_RAMP = ramp_between(((159, 90), (173, 98)), ((175, 58), (189, 66)))
RAMPS = (LEFT_RAMP, CENTER_RAMP, RIGHT_RAMP)


def cells_of(shape: Shape, solid: Solid) -> list[int]:
    left, top, right, bottom = shape.bounds()
    margin = solid[7] // SUB + 1
    columns = range(max(0, (left - margin) // CELL), min(GRID_COLUMNS - 1, (right + margin) // CELL) + 1)
    rows = range(max(0, (top - margin) // CELL), min(GRID_ROWS - 1, (bottom + margin) // CELL) + 1)
    return [row * GRID_COLUMNS + column for row in rows for column in columns]


def compile_cells(table: Table) -> Cells:
    cells: list[list[Solid]] = [[] for _ in range(GRID_COLUMNS * GRID_ROWS)]
    for shape in table.every_shape():
        solid = shape.solid()
        for index in cells_of(shape, solid):
            cells[index].append(solid)
    return tuple(tuple(cell) for cell in cells)


def cell_at(x: int, y: int) -> int:
    column = max(0, min(GRID_COLUMNS - 1, x // SUB // CELL))
    row = max(0, min(GRID_ROWS - 1, y // SUB // CELL))
    return row * GRID_COLUMNS + column
