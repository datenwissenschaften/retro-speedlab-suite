import heapq
from functools import lru_cache

from retrospeedlab.games.windrung.balloon import DRAFTS
from retrospeedlab.games.windrung.codes import BLOCKED
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.field import COURSE_CACHE, kind, mailbox_tile, start_point
from retrospeedlab.games.windrung.tuning import BURN, FAN, HALF_TILE, LAYER_ROWS, MOST_VY, ROWS, TILE, TILE_SUBPIXELS

UNREACHABLE = 0xFFFF
TURN_FRAMES = 4
MOVES = tuple((step_x, step_y) for step_y in (-1, 0, 1) for step_x in (-1, 0, 1) if step_x or step_y)


def horizontal_frames(wind: int, step: int) -> int | None:
    if not step:
        return 0 if abs(wind) <= FAN + BURN // 2 else None
    speed = step * wind + FAN
    return TILE_SUBPIXELS // speed if speed > 0 else None


def vertical_frames(draft: int, step: int) -> int:
    if not step:
        return 0
    return TILE_SUBPIXELS // min(MOST_VY, BURN + step * draft)


def open_tile(course: Course, column: int, row: int) -> bool:
    return kind(course, column, row) not in BLOCKED


def move_frames(course: Course, origin: tuple[int, int], move: tuple[int, int]) -> int | None:
    column, row = origin
    step_x, step_y = move
    if not open_tile(course, column + step_x, row + step_y):
        return None
    if step_x and step_y and not (open_tile(course, column + step_x, row) and open_tile(course, column, row + step_y)):
        return None
    wind = course.winds[row // LAYER_ROWS]
    pinned = not step_x and wind and not open_tile(course, column + (1 if wind > 0 else -1), row)
    across = 0 if pinned else horizontal_frames(wind, step_x)
    if across is None:
        return None
    here = kind(course, column, row)
    upward = vertical_frames(DRAFTS[here] if here in DRAFTS else 0, step_y)
    return max(across, upward) + (TURN_FRAMES if step_y else 0)


@lru_cache(maxsize=COURSE_CACHE)
def distances(course: Course) -> tuple[int, ...]:
    width = course.width
    far = [UNREACHABLE] * (width * ROWS)
    goal = mailbox_tile(course)
    far[goal[1] * width + goal[0]] = 0
    frontier = [(0, goal)]
    while frontier:
        cost, (column, row) = heapq.heappop(frontier)
        if cost > far[row * width + column]:
            continue
        for step_x, step_y in MOVES:
            origin = (column - step_x, row - step_y)
            if not (0 <= origin[0] < width and 0 <= origin[1] < ROWS) or not open_tile(course, *origin):
                continue
            frames = move_frames(course, origin, (step_x, step_y))
            spot = origin[1] * width + origin[0]
            if frames is not None and cost + frames < far[spot]:
                far[spot] = cost + frames
                heapq.heappush(frontier, (cost + frames, origin))
    return tuple(far)


def tile_distance(course: Course, column: int, row: int) -> int:
    if not (0 <= column < course.width and 0 <= row < ROWS):
        return UNREACHABLE
    return distances(course)[row * course.width + column]


def distance_at(course: Course, point: tuple[int, int]) -> int:
    left, top = (point[0] - HALF_TILE) // TILE, (point[1] - HALF_TILE) // TILE
    share_x, share_y = (point[0] - HALF_TILE) % TILE, (point[1] - HALF_TILE) % TILE
    weighted, total = 0, 0
    for column, row, weight in (
        (left, top, (TILE - share_x) * (TILE - share_y)),
        (left + 1, top, share_x * (TILE - share_y)),
        (left, top + 1, (TILE - share_x) * share_y),
        (left + 1, top + 1, share_x * share_y),
    ):
        far = tile_distance(course, column, row)
        if far < UNREACHABLE and weight:
            weighted, total = weighted + far * weight, total + weight
    return weighted // total if total else UNREACHABLE


def reachable(course: Course) -> bool:
    x, y = start_point(course)
    return tile_distance(course, x // TILE, y // TILE) < UNREACHABLE
