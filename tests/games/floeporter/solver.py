import heapq
from collections.abc import Callable
from itertools import count

from retrospeedlab.games.floeporter.board import DIRECTIONS, Step, lock_frames, move, solved, stuck
from retrospeedlab.games.floeporter.codes import BLOCKED
from retrospeedlab.games.floeporter.layout import GRID, PORTER
from retrospeedlab.games.floeporter.room import Room
from retrospeedlab.games.floeporter.tuning import CELLS

Cost = Callable[[Step], int]
STATE_LIMIT = 1_500_000


def board_of(room: Room) -> bytearray:
    ram = bytearray(GRID + CELLS)
    ram[GRID:] = room.cells
    ram[PORTER] = room.porter
    return ram


def key(ram: bytearray) -> bytes:
    return bytes(ram[GRID:]) + bytes((ram[PORTER],))


def by_moves(step: Step) -> int:
    return 1


def by_frames(step: Step) -> int:
    return lock_frames(step)


def path(parents: dict[bytes, tuple[bytes, int] | None], end: bytes) -> list[int]:
    moves: list[int] = []
    while (link := parents[end]) is not None:
        end, direction = link
        moves.append(direction)
    return moves[::-1]


def solve(room: Room, cost: Cost) -> list[int] | None:
    start = board_of(room)
    parents: dict[bytes, tuple[bytes, int] | None] = {key(start): None}
    spent = {key(start): 0}
    order = count()
    queue = [(0, next(order), start)]
    while queue and len(parents) < STATE_LIMIT:
        frames, _, ram = heapq.heappop(queue)
        here = key(ram)
        if frames > spent[here]:
            continue
        if solved(ram):
            return path(parents, here)
        for direction in DIRECTIONS:
            child = bytearray(ram)
            step = move(child, direction)
            if step.outcome == BLOCKED or stuck(child) and not solved(child):
                continue
            there, total = key(child), frames + cost(step)
            if there in spent and spent[there] <= total:
                continue
            spent[there], parents[there] = total, (here, direction)
            heapq.heappush(queue, (total, next(order), child))
    return None
