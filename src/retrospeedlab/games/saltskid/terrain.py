from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from numpy.typing import NDArray

from retrospeedlab.games.saltskid.codes import ROCK, SAND, TRACK
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.geometry import Track, beside, track_of
from retrospeedlab.games.saltskid.trig import SINE, STEP_SHIFT, STEPS, UNIT
from retrospeedlab.games.saltskid.tuning import CELL

BORDER = 2
ROWS_PER_CHUNK = 16
CACHED_FIELDS = 8
QUARTER = STEPS // 4


@dataclass(slots=True, frozen=True)
class Field:
    columns: int
    rows: int
    kinds: bytes
    nearest: NDArray[np.int32]


def nearest_nodes(track: Track, columns: int, rows: int) -> tuple[NDArray[np.int32], NDArray[np.int64]]:
    nodes = np.asarray(track.nodes, dtype=np.int64)
    xs = np.arange(columns, dtype=np.int64) * CELL + CELL // 2
    nearest = np.zeros((rows, columns), dtype=np.int32)
    squared = np.zeros((rows, columns), dtype=np.int64)
    for top in range(0, rows, ROWS_PER_CHUNK):
        ys = np.arange(top, min(rows, top + ROWS_PER_CHUNK), dtype=np.int64) * CELL + CELL // 2
        dx = xs[None, :, None] - nodes[None, None, :, 0]
        dy = ys[:, None, None] - nodes[None, None, :, 1]
        distance = dx * dx + dy * dy
        index = np.argmin(distance, axis=2)
        nearest[top : top + len(ys)] = index
        squared[top : top + len(ys)] = np.take_along_axis(distance, index[..., None], axis=2)[..., 0]
    return nearest, squared


def lateral(track: Track, nearest: NDArray[np.int32], columns: int, rows: int) -> NDArray[np.int64]:
    nodes = np.asarray(track.nodes, dtype=np.int64)[nearest]
    steps = (np.asarray(track.headings, dtype=np.int64)[nearest] >> STEP_SHIFT) % STEPS
    sines = np.asarray(SINE, dtype=np.int64)
    xs = np.arange(columns, dtype=np.int64)[None, :] * CELL + CELL // 2
    ys = np.arange(rows, dtype=np.int64)[:, None] * CELL + CELL // 2
    return ((ys - nodes[..., 1]) * sines[(steps + QUARTER) % STEPS] - (xs - nodes[..., 0]) * sines[steps]) // UNIT


def paint_rocks(kinds: NDArray[np.uint8], course: Course, track: Track) -> None:
    rows, columns = kinds.shape
    xs = np.arange(columns, dtype=np.int64)[None, :] * CELL + CELL // 2
    ys = np.arange(rows, dtype=np.int64)[:, None] * CELL + CELL // 2
    for rock in course.rocks:
        x, y = beside(track, rock.at, rock.side)
        kinds[(xs - x) ** 2 + (ys - y) ** 2 <= rock.radius**2] = ROCK


def build_field(course: Course) -> Field:
    track = track_of(course)
    columns, rows = course.width // CELL, course.height // CELL
    nearest, squared = nearest_nodes(track, columns, rows)
    side = lateral(track, nearest, columns, rows)
    kinds = np.full((rows, columns), SAND, dtype=np.uint8)
    kinds[squared <= course.half_width**2] = TRACK
    for band in course.bands:
        inside = (nearest >= band.start) & (nearest < band.end) & (side >= band.left) & (side <= band.right)
        kinds[inside] = band.kind
    paint_rocks(kinds, course, track)
    kinds[:BORDER, :] = kinds[-BORDER:, :] = kinds[:, :BORDER] = kinds[:, -BORDER:] = ROCK
    return Field(columns, rows, kinds.tobytes(), nearest)


@lru_cache(maxsize=CACHED_FIELDS)
def field_of(course: Course) -> Field:
    return build_field(course)


def kind_at(field: Field, x: int, y: int) -> int:
    column, row = x // CELL, y // CELL
    if column < 0 or row < 0 or column >= field.columns or row >= field.rows:
        return ROCK
    return field.kinds[row * field.columns + column]
