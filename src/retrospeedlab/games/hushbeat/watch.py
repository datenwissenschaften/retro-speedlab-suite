from dataclasses import dataclass
from functools import cache

from retrospeedlab.games.hushbeat.codes import OPAQUE
from retrospeedlab.games.hushbeat.grid import Room, Watchers, hides, neighbor
from retrospeedlab.games.hushbeat.tuning import COLUMNS, ROWS


@dataclass(slots=True, frozen=True)
class Watch:
    guards: tuple[tuple[int, int], ...]
    origins: tuple[int, ...]
    rays: tuple[tuple[int, ...], ...]
    lamps: tuple[tuple[int, int], ...]
    beams: tuple[tuple[int, ...], ...]
    bodies: frozenset[int]
    lit: frozenset[int]
    hot: frozenset[int]


def ray(room: Room, origin: int, facing: int, sight: int) -> tuple[int, ...]:
    cells: list[int] = []
    cell = neighbor(origin, facing)
    while cell is not None and len(cells) < sight and room.tiles[cell] not in OPAQUE:
        cells.append(cell)
        cell = neighbor(cell, facing)
    return tuple(cells)


def pool(center: int, reach: int) -> tuple[int, ...]:
    column, row = center % COLUMNS, center // COLUMNS
    return tuple(
        (row + dy) * COLUMNS + column + dx
        for dy in range(-reach, reach + 1)
        for dx in range(-reach, reach + 1)
        if abs(dx) + abs(dy) <= reach and 0 <= column + dx < COLUMNS and 0 <= row + dy < ROWS
    )


def look(room: Room, cast: Watchers, beat: int) -> Watch:
    guards = tuple(patrol.steps[beat % len(patrol.steps)] for patrol in cast.patrols)
    rays = tuple(ray(room, cell, facing, patrol.sight) for (cell, facing), patrol in zip(guards, cast.patrols))
    rays += tuple(ray(room, eye.cell, eye.turns[beat % len(eye.turns)], eye.sight) for eye in cast.eyes)
    lamps = tuple((sweep.centers[beat % len(sweep.centers)], sweep.reach) for sweep in cast.sweeps)
    beams = tuple(beam.cells for beam in cast.beams if beam.pattern[beat % len(beam.pattern)])
    lit = {cell for cells in rays for cell in cells} | {cell for center, reach in lamps for cell in pool(center, reach)}
    hot = frozenset(cell for cells in beams for cell in cells)
    origins = tuple(cell for cell, _ in guards) + tuple(eye.cell for eye in cast.eyes)
    bodies = frozenset(cell for cell, _ in guards)
    return Watch(guards, origins, rays, lamps, beams, bodies, frozenset(lit), hot)


@cache
def watch_at(room: Room, cast: int, beat: int) -> Watch:
    return look(room, room.casts[cast], beat)


def watching(room: Room, taken: int, beat: int) -> Watch:
    cast = min(taken, len(room.casts) - 1)
    return watch_at(room, cast, beat % room.casts[cast].period)


def spotted(room: Room, watch: Watch, cell: int) -> bool:
    return cell in watch.bodies or cell in watch.hot or (cell in watch.lit and not hides(room, cell))
