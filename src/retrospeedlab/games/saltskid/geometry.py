import math
from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.saltskid.course import Course, Point
from retrospeedlab.games.saltskid.trig import angle_of, cosine, scaled, sine, wrapped
from retrospeedlab.games.saltskid.tuning import (
    NODE_SPACING,
    NODE_UNITS,
    RIVAL_LOOKAHEAD,
    RIVAL_SLOW_CAP,
    RIVAL_SLOW_SHIFT,
)

SAMPLES = 24
ALPHA = 0.5
CURVE_REACH = 2
FULL = 256
MIN_NODES = 16
CACHED_TRACKS = 8

FloatPoint = tuple[float, float]


@dataclass(slots=True, frozen=True)
class Track:
    nodes: tuple[Point, ...]
    headings: tuple[int, ...]
    slow: tuple[int, ...]
    normals: tuple[Point, ...]
    count: int

    def lap_units(self) -> int:
        return self.count * NODE_UNITS


def knot(start: FloatPoint, end: FloatPoint, time: float) -> float:
    return time + max(1e-6, math.dist(start, end) ** ALPHA)


def mix(first: FloatPoint, second: FloatPoint, low: float, high: float, time: float) -> FloatPoint:
    weight = (time - low) / (high - low)
    return first[0] + (second[0] - first[0]) * weight, first[1] + (second[1] - first[1]) * weight


def spline_piece(p0: FloatPoint, p1: FloatPoint, p2: FloatPoint, p3: FloatPoint) -> list[FloatPoint]:
    t0 = 0.0
    t1 = knot(p0, p1, t0)
    t2 = knot(p1, p2, t1)
    t3 = knot(p2, p3, t2)
    points: list[FloatPoint] = []
    for sample in range(SAMPLES):
        time = t1 + (t2 - t1) * sample / SAMPLES
        a1, a2, a3 = mix(p0, p1, t0, t1, time), mix(p1, p2, t1, t2, time), mix(p2, p3, t2, t3, time)
        b1, b2 = mix(a1, a2, t0, t2, time), mix(a2, a3, t1, t3, time)
        points.append(mix(b1, b2, t1, t2, time))
    return points


def dense_loop(points: tuple[Point, ...]) -> list[FloatPoint]:
    floats = [(float(x), float(y)) for x, y in points]
    count = len(floats)
    loop: list[FloatPoint] = []
    for index in range(count):
        quad = [floats[(index + offset) % count] for offset in (-1, 0, 1, 2)]
        loop.extend(spline_piece(quad[0], quad[1], quad[2], quad[3]))
    return loop


def resampled(loop: list[FloatPoint]) -> tuple[Point, ...]:
    closed = [*loop, loop[0]]
    lengths = [0.0]
    for first, second in zip(closed, closed[1:]):
        lengths.append(lengths[-1] + math.dist(first, second))
    count = max(MIN_NODES, round(lengths[-1] / NODE_SPACING))
    nodes: list[Point] = []
    piece = 0
    for index in range(count):
        target = lengths[-1] * index / count
        while lengths[piece + 1] < target:
            piece += 1
        x, y = mix(closed[piece], closed[piece + 1], lengths[piece], lengths[piece + 1], target)
        nodes.append((round(x), round(y)))
    return tuple(nodes)


def slowdowns(headings: tuple[int, ...]) -> tuple[int, ...]:
    count = len(headings)
    bends = [
        abs(wrapped(headings[(index + CURVE_REACH) % count] - headings[(index - CURVE_REACH) % count]))
        for index in range(count)
    ]
    ahead = [max(bends[(index + step) % count] for step in range(RIVAL_LOOKAHEAD)) for index in range(count)]
    return tuple(FULL - min(RIVAL_SLOW_CAP, bend >> RIVAL_SLOW_SHIFT) for bend in ahead)


@lru_cache(maxsize=CACHED_TRACKS)
def track_of(course: Course) -> Track:
    nodes = resampled(dense_loop(course.points))
    count = len(nodes)
    headings = tuple(
        angle_of(
            nodes[(index + 1) % count][0] - nodes[index - 1][0], nodes[(index + 1) % count][1] - nodes[index - 1][1]
        )
        for index in range(count)
    )
    normals = tuple((-sine(angle), cosine(angle)) for angle in headings)
    return Track(nodes, headings, slowdowns(headings), normals, count)


def node(track: Track, absolute: int) -> Point:
    return track.nodes[absolute % track.count]


def heading(track: Track, absolute: int) -> int:
    return track.headings[absolute % track.count]


def beside(track: Track, absolute: int, side: int) -> Point:
    index = absolute % track.count
    x, y = track.nodes[index]
    normal_x, normal_y = track.normals[index]
    return x + scaled(normal_x, side), y + scaled(normal_y, side)


def along(track: Track, units: int, side: int) -> Point:
    absolute, fraction = divmod(units, NODE_UNITS)
    x0, y0 = beside(track, absolute, side)
    x1, y1 = beside(track, absolute + 1, side)
    return x0 + (x1 - x0) * fraction // NODE_UNITS, y0 + (y1 - y0) * fraction // NODE_UNITS
