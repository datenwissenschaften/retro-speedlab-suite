from math import isqrt

from retrospeedlab.games.tiltknight.board import BASE, Table
from retrospeedlab.games.tiltknight.geometry import Circle, Shape
from retrospeedlab.games.tiltknight.tuning import BALL_RADIUS

CLEARANCE = 2 * BALL_RADIUS + 2
SAMPLES = 8


def points(shape: Shape) -> list[tuple[int, int]]:
    if isinstance(shape, Circle):
        return [shape.center]
    (x1, y1), (x2, y2) = shape.start, shape.end
    return [(x1 + (x2 - x1) * step // SAMPLES, y1 + (y2 - y1) * step // SAMPLES) for step in range(SAMPLES + 1)]


def gap(first: Shape, second: Shape) -> int:
    radius = sum(shape.radius for shape in (first, second) if isinstance(shape, Circle))
    nearest = min(isqrt((ax - bx) ** 2 + (ay - by) ** 2) for ax, ay in points(first) for bx, by in points(second))
    return nearest - radius


def open_around_every_shield(table: Table) -> bool:
    ramp = () if table.ramp is None else (*table.ramp.walls, table.ramp.gate)
    shields = table.shields()
    others = [*BASE, *ramp, *(shape for shape in table.shapes if shape not in shields)]
    return all(gap(shield, other) >= CLEARANCE for shield in shields for other in others)


def open_lift(table: Table) -> bool:
    if table.ramp is None:
        return True
    lift = (*table.ramp.walls, table.ramp.gate)
    return all(gap(side, shape) >= CLEARANCE for side in lift for shape in table.shapes)
