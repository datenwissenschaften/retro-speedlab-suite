from functools import cache

from retrospeedlab.games.hushbeat.codes import EAST, NORTH, SOUTH, WEST
from retrospeedlab.games.hushbeat.grid import Beam, Eye, Patrol, Room, Sweep, Watchers
from retrospeedlab.games.hushbeat.tuning import COLUMNS, ROWS
from retrospeedlab.games.hushbeat.world_map import ROOMS

ACROSS, UPSIDE_DOWN = 1, 2
FLIPS = 4
ACROSS_TURNS = {EAST: WEST, WEST: EAST}
UPSIDE_DOWN_TURNS = {NORTH: SOUTH, SOUTH: NORTH}


def flip_cell(cell: int, flips: int) -> int:
    column, row = cell % COLUMNS, cell // COLUMNS
    if flips & ACROSS:
        column = COLUMNS - 1 - column
    if flips & UPSIDE_DOWN:
        row = ROWS - 1 - row
    return row * COLUMNS + column


def flip_direction(direction: int, flips: int) -> int:
    if flips & ACROSS and direction in ACROSS_TURNS:
        return ACROSS_TURNS[direction]
    if flips & UPSIDE_DOWN and direction in UPSIDE_DOWN_TURNS:
        return UPSIDE_DOWN_TURNS[direction]
    return direction


def flip_cells(cells: tuple[int, ...], flips: int) -> tuple[int, ...]:
    return tuple(flip_cell(cell, flips) for cell in cells)


def flip_patrol(patrol: Patrol, flips: int) -> Patrol:
    steps = tuple((flip_cell(cell, flips), flip_direction(facing, flips)) for cell, facing in patrol.steps)
    return Patrol(steps, patrol.sight)


def flip_eye(eye: Eye, flips: int) -> Eye:
    return Eye(flip_cell(eye.cell, flips), tuple(flip_direction(turn, flips) for turn in eye.turns), eye.sight)


def flip_watchers(cast: Watchers, flips: int) -> Watchers:
    return Watchers(
        tuple(flip_patrol(patrol, flips) for patrol in cast.patrols),
        tuple(Sweep(flip_cells(sweep.centers, flips), sweep.reach) for sweep in cast.sweeps),
        tuple(
            Beam(flip_cells(beam.cells, flips), flip_direction(beam.direction, flips), beam.pattern)
            for beam in cast.beams
        ),
        tuple(flip_eye(eye, flips) for eye in cast.eyes),
        cast.period,
    )


@cache
def mirrored(heist: int, index: int, flips: int) -> Room:
    room = ROOMS[heist][index]
    tiles = [0] * len(room.tiles)
    for cell, code in enumerate(room.tiles):
        tiles[flip_cell(cell, flips)] = code
    return Room(
        room.name,
        tuple(tiles),
        flip_cell(room.start, flips),
        flip_cell(room.exit, flips),
        tuple(sorted(flip_cells(room.loot, flips))),
        flip_cell(room.prize, flips),
        tuple(flip_watchers(cast, flips) for cast in room.casts),
        room.caged,
    )
