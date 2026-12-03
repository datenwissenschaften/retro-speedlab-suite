from dataclasses import dataclass
from math import isqrt

from retrospeedlab.games.tiltknight.tuning import BALL_RADIUS, SUB, UNIT

Point = tuple[int, int]
Solid = tuple[int, int, int, int, int, int, int, int]


@dataclass(slots=True, frozen=True)
class Segment:
    start: Point
    end: Point
    kind: int
    index: int

    def solid(self) -> Solid:
        dx, dy = (self.end[0] - self.start[0]) * SUB, (self.end[1] - self.start[1]) * SUB
        length = isqrt(dx * dx + dy * dy)
        x, y = self.start[0] * SUB, self.start[1] * SUB
        return self.kind, self.index, x, y, dx * UNIT // length, dy * UNIT // length, length, BALL_RADIUS * SUB

    def middle(self) -> Point:
        return (self.start[0] + self.end[0]) // 2, (self.start[1] + self.end[1]) // 2

    def bounds(self) -> tuple[int, int, int, int]:
        (x1, y1), (x2, y2) = self.start, self.end
        return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


@dataclass(slots=True, frozen=True)
class Circle:
    center: Point
    radius: int
    kind: int
    index: int

    def solid(self) -> Solid:
        x, y = self.center[0] * SUB, self.center[1] * SUB
        return self.kind, self.index, x, y, 0, 0, 0, (BALL_RADIUS + self.radius) * SUB

    def bounds(self) -> tuple[int, int, int, int]:
        x, y, r = self.center[0], self.center[1], self.radius
        return x - r, y - r, x + r, y + r


Shape = Segment | Circle


def chain(points: tuple[Point, ...], kind: int) -> tuple[Segment, ...]:
    return tuple(Segment(start, end, kind, 0) for start, end in zip(points, points[1:]))


def mirror_point(point: Point, middle: int) -> Point:
    return 2 * middle - point[0], point[1]


def mirrored(shape: Shape, middle: int) -> Shape:
    if isinstance(shape, Circle):
        return Circle(mirror_point(shape.center, middle), shape.radius, shape.kind, shape.index)
    return Segment(mirror_point(shape.start, middle), mirror_point(shape.end, middle), shape.kind, shape.index)


def nearest(x: int, y: int, solid: Solid) -> tuple[int, int, int]:
    ax, ay, ux, uy, length = solid[2], solid[3], solid[4], solid[5], solid[6]
    along = max(0, min(length, ((x - ax) * ux + (y - ay) * uy) // UNIT))
    return ax + ux * along // UNIT, ay + uy * along // UNIT, along


def outward(x: int, y: int, spot: Point, reach: int) -> Point | None:
    dx, dy = x - spot[0], y - spot[1]
    squared = dx * dx + dy * dy
    if squared >= reach * reach:
        return None
    distance = isqrt(squared)
    if not distance:
        return 0, -UNIT
    return dx * UNIT // distance, dy * UNIT // distance
