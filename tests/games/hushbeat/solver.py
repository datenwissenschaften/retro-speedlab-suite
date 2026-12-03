from dataclasses import dataclass
from functools import cache

from retrospeedlab.games.hushbeat.codes import EAST, NO_MOVE, NORTH, SOUTH, WEST
from retrospeedlab.games.hushbeat.grid import Room
from retrospeedlab.games.hushbeat.mirror import flip_direction, mirrored
from retrospeedlab.games.hushbeat.rules import dashing, heading, locked_cells, loot_bit, move_code, resolve
from retrospeedlab.games.hushbeat.tuning import DASH_COOLDOWN
from retrospeedlab.games.hushbeat.watch import watching

MAX_BEATS = 400
DIRECTIONS = (EAST, WEST, NORTH, SOUTH)
MOVES = (NO_MOVE, *(move_code(d, False) for d in DIRECTIONS), *(move_code(d, True) for d in DIRECTIONS))


@dataclass(slots=True, frozen=True)
class Spot:
    cell: int
    taken: int


@dataclass(slots=True, frozen=True)
class Landing:
    spot: Spot
    dash_wait: int


def land(room: Room, beat: int, spot: Spot, dash_wait: int, move: int) -> Landing | None:
    dash_wait = max(0, dash_wait - 1)
    if dashing(move) and dash_wait:
        return None
    count = spot.taken.bit_count()
    before = watching(room, count, max(0, beat - 1))
    outcome = resolve(room, watching(room, count, beat), before, spot.cell, move, locked_cells(room, spot.taken))
    if outcome.caught or outcome.bumped:
        return None
    taken = spot.taken
    for cell in outcome.path:
        if cell in room.loot:
            taken |= loot_bit(room, cell)
    return Landing(Spot(outcome.end, taken), DASH_COOLDOWN if len(outcome.path) > 1 else dash_wait)


def moves_to(links: list[dict[Spot, tuple[Spot, int]]], spot: Spot) -> tuple[int, ...]:
    moves: list[int] = []
    for layer in reversed(links):
        spot, move = layer[spot]
        moves.append(move)
    return tuple(reversed(moves))


@cache
def solve(room: Room) -> tuple[int, ...]:
    start = Spot(room.start, 0)
    if land(room, 0, start, 0, NO_MOVE) is None:
        raise RuntimeError(f"{room.name} spots Juno on her start")
    frontier = {start: 0}
    links: list[dict[Spot, tuple[Spot, int]]] = []
    for beat in range(1, MAX_BEATS + 1):
        layer: dict[Spot, int] = {}
        links.append({})
        for spot, dash_wait in frontier.items():
            for move in MOVES:
                landing = land(room, beat, spot, dash_wait, move)
                if landing is None:
                    continue
                if landing.spot.cell == room.exit:
                    links[-1][landing.spot] = (spot, move)
                    return moves_to(links, landing.spot)
                if landing.spot not in layer or landing.dash_wait < layer[landing.spot]:
                    layer[landing.spot], links[-1][landing.spot] = landing.dash_wait, (spot, move)
        frontier = layer
    raise RuntimeError(f"No way through {room.name} in {MAX_BEATS} beats")


def flip_move(move: int, flips: int) -> int:
    return move if move == NO_MOVE else move_code(flip_direction(heading(move), flips), dashing(move))


def mirrored_plan(heist: int, index: int, flips: int) -> tuple[int, ...]:
    return tuple(flip_move(move, flips) for move in solve(mirrored(heist, index, 0)))


def escapes(room: Room, moves: tuple[int, ...]) -> bool:
    spot, dash_wait = Spot(room.start, 0), 0
    if land(room, 0, spot, dash_wait, NO_MOVE) is None:
        return False
    for beat, move in enumerate(moves, start=1):
        landing = land(room, beat, spot, dash_wait, move)
        if landing is None:
            return False
        spot, dash_wait = landing.spot, landing.dash_wait
    return spot.cell == room.exit
