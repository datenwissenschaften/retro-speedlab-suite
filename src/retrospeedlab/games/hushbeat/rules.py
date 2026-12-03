from dataclasses import dataclass

from retrospeedlab.games.hushbeat.codes import DASH_BIT, NO_MOVE, SOLID
from retrospeedlab.games.hushbeat.grid import Room, neighbor
from retrospeedlab.games.hushbeat.watch import Watch, spotted

DIRECTION_MASK = 0x0F


@dataclass(slots=True, frozen=True)
class Outcome:
    path: tuple[int, ...]
    end: int
    bumped: bool
    caught: bool


def move_code(direction: int, dash: bool) -> int:
    return direction + 1 | (DASH_BIT if dash else 0)


def heading(move: int) -> int:
    return (move & DIRECTION_MASK) - 1


def dashing(move: int) -> bool:
    return bool(move & DASH_BIT)


def loot_bit(room: Room, cell: int) -> int:
    return 1 << room.loot.index(cell)


def every_loot(room: Room) -> int:
    return (1 << len(room.loot)) - 1


def locked_cells(room: Room, taken: int) -> frozenset[int]:
    prize = loot_bit(room, room.prize)
    if taken & prize:
        return frozenset()
    if room.caged and taken | prize != every_loot(room):
        return frozenset({room.exit, room.prize})
    return frozenset({room.exit})


def passable(room: Room, cell: int | None, locked: frozenset[int]) -> bool:
    return cell is not None and room.tiles[cell] not in SOLID and cell not in locked


def walk(room: Room, start: int, move: int, locked: frozenset[int]) -> tuple[tuple[int, ...], bool]:
    if move == NO_MOVE:
        return (), False
    first = neighbor(start, heading(move))
    if first is None or not passable(room, first, locked):
        return (), True
    second = neighbor(first, heading(move)) if dashing(move) else None
    return ((first, second) if second is not None and passable(room, second, locked) else (first,)), False


def swapped(now: Watch, before: Watch, start: int, path: tuple[int, ...]) -> bool:
    return bool(path) and any(
        was == path[0] and cell == start for (was, _), (cell, _) in zip(before.guards, now.guards)
    )


def resolve(room: Room, now: Watch, before: Watch, start: int, move: int, locked: frozenset[int]) -> Outcome:
    path, bumped = walk(room, start, move, locked)
    seen = any(spotted(room, now, cell) for cell in path or (start,))
    return Outcome(path, path[-1] if path else start, bumped, seen or swapped(now, before, start, path))
