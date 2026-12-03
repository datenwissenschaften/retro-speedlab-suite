from functools import lru_cache

from retrospeedlab.games.floeporter.board import DELTAS, DIRECTIONS, kind, move, neighbor, open_floor
from retrospeedlab.games.floeporter.codes import CRATE, DOCK, ICE, PUSHED, RIDGE, SEA, SLIPPERY, SNOW, THIN, WATER
from retrospeedlab.games.floeporter.layout import GRID, PORTER
from retrospeedlab.games.floeporter.room import Room
from retrospeedlab.games.floeporter.tuning import CELLS, COLUMNS, ROWS
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

WIDTH_FIRST, WIDTH_CAP = 6, 11
HEIGHT_FIRST, HEIGHT_CAP = 5, 8
CRATES_FIRST, CRATES_CAP, LEVELS_PER_CRATE = 1, 4, 3
LEVELS_PER_WIDTH, LEVELS_PER_HEIGHT = 2, 3
PULLS_FIRST, PULLS_CAP, LEVELS_PER_PULL = 2, 5, 4
OBSTACLE_SHARE, SNOW_SHARE = 9, 14
THIN_FIRST, THIN_STEP, THIN_CAP = 40, 16, 200
CAPPED_FROM = 12
PULL_LIMIT = 60
CHANCE_RANGE = 256
STATE = 0
WORD_BYTES = 2
LEVEL_CACHE = 64
Board = bytearray
Pull = tuple[int, int, int, int]


def ramp(first: int, cap: int, number: int, per: int) -> int:
    return min(cap, first + number // per)


def room_width(number: int) -> int:
    return ramp(WIDTH_FIRST, WIDTH_CAP, number, LEVELS_PER_WIDTH)


def room_height(number: int) -> int:
    return ramp(HEIGHT_FIRST, HEIGHT_CAP, number, LEVELS_PER_HEIGHT)


def crate_count(number: int) -> int:
    return ramp(CRATES_FIRST, CRATES_CAP, number, LEVELS_PER_CRATE)


def pull_target(number: int) -> int:
    return crate_count(number) * ramp(PULLS_FIRST, PULLS_CAP, number, LEVELS_PER_PULL)


def thin_chance(number: int) -> int:
    return min(THIN_CAP, THIN_FIRST + number * THIN_STEP)


def pick(state: bytearray, choices: int) -> int:
    return next_random(state, STATE) * choices // CHANCE_RANGE


def roll(state: bytearray, chance: int) -> bool:
    return next_random(state, STATE) < chance


def free_cells(board: Board) -> list[int]:
    return [index for index in range(CELLS) if open_floor(board, index)]


def reach(board: Board, start: int) -> set[int]:
    seen, frontier = {start}, [start]
    while frontier:
        here = frontier.pop()
        for direction in DIRECTIONS:
            spot = neighbor(here, direction)
            if spot is not None and spot not in seen and open_floor(board, spot):
                seen.add(spot)
                frontier.append(spot)
    return seen


def floe(state: bytearray, number: int) -> Board | None:
    board = bytearray(GRID + CELLS)
    width, height = room_width(number), room_height(number)
    left, top = (COLUMNS - width) // 2, (ROWS - height) // 2
    for row in range(top, top + height):
        for column in range(left, left + width):
            corner = row in (top, top + height - 1) and column in (left, left + width - 1)
            board[GRID + row * COLUMNS + column] = SEA if corner and roll(state, CHANCE_RANGE // 2) else ICE
    floor = free_cells(board)
    for index in floor:
        if pick(state, OBSTACLE_SHARE) == 0:
            board[GRID + index] = RIDGE if roll(state, CHANCE_RANGE // 2) else WATER
        elif pick(state, SNOW_SHARE) == 0:
            board[GRID + index] = SNOW
    floor = free_cells(board)
    return board if floor and len(reach(board, floor[0])) == len(floor) else None


def place(state: bytearray, board: Board, number: int) -> bool:
    if len(free_cells(board)) <= crate_count(number) * 2:
        return False
    for _ in range(crate_count(number)):
        floor = free_cells(board)
        board[GRID + floor[pick(state, len(floor))]] = DOCK | CRATE
    floor = free_cells(board)
    board[PORTER] = floor[pick(state, len(floor))]
    return True


def origins(board: Board, crate: int, direction: int) -> list[int]:
    ahead = neighbor(crate, direction)
    if kind(board, crate) in SLIPPERY and open_floor(board, ahead):
        return []
    found: list[int] = []
    back = direction ^ 1
    spot = neighbor(crate, back)
    while spot is not None and open_floor(board, spot):
        found.append(spot)
        if kind(board, spot) not in SLIPPERY:
            break
        spot = neighbor(spot, back)
    return found


def pulls(board: Board) -> list[Pull]:
    reached = reach(board, board[PORTER])
    found: list[Pull] = []
    for crate in range(CELLS):
        if not board[GRID + crate] & CRATE:
            continue
        for direction in DIRECTIONS:
            for origin in origins(board, crate, direction):
                stand = neighbor(origin, direction ^ 1)
                if origin in reached and stand is not None and open_floor(board, stand):
                    found.append((crate, origin, direction, stand))
    return found


def pull(board: Board, chosen: Pull) -> None:
    crate, origin, _, stand = chosen
    board[GRID + crate] ^= CRATE
    board[GRID + origin] |= CRATE
    board[PORTER] = stand


def route_to(board: Board, goal: int) -> list[int]:
    parents: dict[int, tuple[int, int] | None] = {board[PORTER]: None}
    frontier = [board[PORTER]]
    while goal not in parents:
        here = frontier.pop(0)
        for direction in DIRECTIONS:
            spot = neighbor(here, direction)
            if spot is not None and spot not in parents and open_floor(board, spot):
                parents[spot] = (here, direction)
                frontier.append(spot)
    route: list[int] = []
    while (link := parents[goal]) is not None:
        goal, direction = link
        route.append(direction)
    return route[::-1]


def resting(board: Board) -> bool:
    return any(kind(board, index) == DOCK and board[GRID + index] & CRATE for index in range(CELLS))


def scramble(state: bytearray, board: Board, number: int) -> list[Pull] | None:
    history: list[Pull] = []
    while len(history) < PULL_LIMIT:
        options = pulls(board)
        settled = len(history) > crate_count(number) and not resting(board)
        if settled and (len(history) >= pull_target(number) or not options):
            return history
        if not options:
            return None
        chosen = options[pick(state, len(options))]
        pull(board, chosen)
        history.append(chosen)
    return None


def replayed(board: Board, history: list[Pull]) -> tuple[list[int], list[int], set[int]]:
    played, moves, visits, touched = bytearray(board), list[int](), [board[PORTER]], set[int]()
    for _, _, direction, stand in reversed(history):
        for step in [*route_to(played, stand), direction]:
            outcome = move(played, step)
            moves.append(step)
            visits.append(played[PORTER])
            if outcome.outcome == PUSHED:
                touched |= set(lane(outcome.crate_from, outcome.crate_to, step))
    return moves, visits, touched


def lane(start: int, end: int, direction: int) -> list[int]:
    cells, spot = [start], start
    while spot != end:
        spot = spot + DELTAS[direction][0] * COLUMNS + DELTAS[direction][1]
        cells.append(spot)
    return cells


def thin_out(state: bytearray, board: Board, visits: list[int], touched: set[int], number: int) -> None:
    for index in sorted(set(visits)):
        once = visits.count(index) == 1 and index not in touched and kind(board, index) == ICE
        if once and roll(state, thin_chance(number)):
            board[GRID + index] = THIN


def attempt(state: bytearray, number: int) -> tuple[Room, tuple[int, ...]] | None:
    board = floe(state, number)
    if board is None or not place(state, board, number):
        return None
    history = scramble(state, board, number)
    if history is None:
        return None
    moves, visits, touched = replayed(board, history)
    thin_out(state, board, visits, touched, number)
    return Room(bytes(board[GRID:]), board[PORTER], len(moves)), tuple(moves)


@lru_cache(maxsize=LEVEL_CACHE)
def endless_build(seed: int, number: int) -> tuple[Room, tuple[int, ...]]:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    while True:
        built = attempt(state, number)
        if built is not None:
            return built


def endless_room(seed: int, number: int) -> Room:
    return endless_build(seed, number)[0]
