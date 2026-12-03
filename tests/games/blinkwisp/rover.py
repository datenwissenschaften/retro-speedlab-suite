from collections import deque

from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import BACKSLASH, BRAZIER, PIT, SLASH, TIMBER
from retrospeedlab.games.blinkwisp.grid import HERO_SOLID, WISP_SOLID, cell_at, cell_code, wisp_tile
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROOM_HEIGHT, ROOM_WIDTH, ROWS
from retrospeedlab.games.shared.ram import Memory

NAMES = {
    (1, 0): "RIGHT",
    (-1, 0): "LEFT",
    (0, 1): "DOWN",
    (0, -1): "UP",
    (1, 1): "DOWN+RIGHT",
    (-1, 1): "DOWN+LEFT",
    (1, -1): "UP+RIGHT",
    (-1, -1): "UP+LEFT",
}
STRAIGHT = ((1, 0), (-1, 0), (0, 1), (0, -1))
RAY_LIMIT = COLUMNS + ROWS
LINE_STEP = 4
Aim = tuple[int, str]
Crossing = tuple[int, int]


def inside(column: int, row: int) -> bool:
    return 0 <= column < COLUMNS and 0 <= row < ROWS


def walkable(ram: Memory, room: Room, cell: int) -> bool:
    code = cell_code(ram, room, cell)
    return code not in HERO_SOLID and code != PIT


def hero_cell(ram: Memory) -> int:
    x, y = hero_center(ram)
    return cell_at(min(ROOM_WIDTH - 1, max(0, x)), min(ROOM_HEIGHT - 1, max(0, y)))


def region(ram: Memory, room: Room) -> dict[int, int]:
    start = hero_cell(ram)
    parents = {start: start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for dx, dy in STRAIGHT:
            column, row = cell % COLUMNS + dx, cell // COLUMNS + dy
            neighbour = row * COLUMNS + column
            if inside(column, row) and neighbour not in parents and walkable(ram, room, neighbour):
                parents[neighbour] = cell
                queue.append(neighbour)
    return parents


def route(parents: dict[int, int], target: int) -> list[int]:
    cells = [target]
    while parents[cells[-1]] != cells[-1]:
        cells.append(parents[cells[-1]])
    return cells[::-1]


def reflected(code: int, dx: int, dy: int) -> tuple[int, int]:
    if code == SLASH:
        return -dy, -dx
    if code == BACKSLASH:
        return dy, dx
    return dx, dy


def stand_for(ram: Memory, room: Room, reach: dict[int, int], brazier: int, dx: int, dy: int) -> Aim | None:
    column, row = brazier % COLUMNS, brazier // COLUMNS
    for _ in range(RAY_LIMIT):
        column, row = column + dx, row + dy
        if not inside(column, row):
            return None
        cell = row * COLUMNS + column
        code = cell_code(ram, room, cell)
        if code in WISP_SOLID:
            return None
        if cell in reach:
            return cell, NAMES[(-dx, -dy)]
        dx, dy = reflected(code, dx, dy)
    return None


def aim(ram: Memory, room: Room, reach: dict[int, int], brazier: int) -> Aim | None:
    order = list(reach)
    stands = [stand for dx, dy in STRAIGHT if (stand := stand_for(ram, room, reach, brazier, dx, dy)) is not None]
    return min(stands, key=lambda stand: order.index(stand[0]), default=None)


def landing(ram: Memory, room: Room, reach: dict[int, int], cell: int) -> int | None:
    column, row = cell % COLUMNS, cell // COLUMNS
    gap = False
    for next_column in range(column + 1, COLUMNS):
        ahead = row * COLUMNS + next_column
        if cell_code(ram, room, ahead) in WISP_SOLID or ahead in reach:
            return None
        if walkable(ram, room, ahead):
            return ahead if gap else None
        gap = True
    return None


def crossing(ram: Memory, room: Room, reach: dict[int, int]) -> Crossing | None:
    for cell in reach:
        target = landing(ram, room, reach, cell)
        if target is not None:
            return cell, target
    return None


def burns_timber(ram: Memory, room: Room, reach: dict[int, int], cell: int) -> bool:
    if cell % COLUMNS == 0 or room.tiles[cell - 1] != BRAZIER:
        return False
    ahead = cell + 1
    while ahead % COLUMNS and ahead in reach:
        ahead += 1
    return bool(ahead % COLUMNS) and cell_code(ram, room, ahead) == TIMBER


def fire_stand(ram: Memory, room: Room, reach: dict[int, int]) -> int | None:
    return next((cell for cell in reach if burns_timber(ram, room, reach, cell)), None)


def toward(source: tuple[int, int], goal: tuple[int, int]) -> str:
    dx, dy = goal[0] - source[0], goal[1] - source[1]
    step_x = (dx > 0) - (dx < 0) if abs(dx) * 2 >= abs(dy) else 0
    step_y = (dy > 0) - (dy < 0) if abs(dy) * 2 >= abs(dx) else 0
    return NAMES[(step_x, step_y)] if step_x or step_y else "RIGHT"


def unlit(room: Room, lit: int) -> list[int]:
    return [cell for index, cell in enumerate(room.braziers) if not lit >> index & 1]


def clear_line(ram: Memory, room: Room, source: tuple[int, int], goal: tuple[int, int]) -> bool:
    steps = max(abs(goal[0] - source[0]), abs(goal[1] - source[1])) // LINE_STEP + 1
    return all(
        wisp_tile(
            ram,
            room,
            source[0] + (goal[0] - source[0]) * step // steps,
            source[1] + (goal[1] - source[1]) * step // steps,
        )
        not in WISP_SOLID
        for step in range(steps + 1)
    )
