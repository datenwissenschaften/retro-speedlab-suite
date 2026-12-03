from retrospeedlab.games.cinderhook.codes import EMPTY, NAILS, SOLID
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import HERO_HALF_HEIGHT, HERO_HALF_WIDTH, ROWS, TILE

LINE_STEP = 6


def tile_at(course: Course, column: int, row: int) -> int:
    if column < 0 or column >= course.columns:
        return SOLID
    if row < 0 or row >= ROWS:
        return EMPTY
    return course.tiles[column * ROWS + row]


def box_codes(course: Course, x: int, y: int) -> set[int]:
    left, right = (x - HERO_HALF_WIDTH) // TILE, (x + HERO_HALF_WIDTH - 1) // TILE
    top, bottom = (y - HERO_HALF_HEIGHT) // TILE, (y + HERO_HALF_HEIGHT - 1) // TILE
    return {tile_at(course, column, row) for column in range(left, right + 1) for row in range(top, bottom + 1)}


def blocked(course: Course, x: int, y: int) -> bool:
    return SOLID in box_codes(course, x, y)


def on_nails(course: Course, x: int, y: int) -> bool:
    return NAILS in box_codes(course, x, y)


def solid_pixel(course: Course, x: int, y: int) -> bool:
    return tile_at(course, x // TILE, y // TILE) == SOLID


def clear_line(course: Course, start: tuple[int, int], end: tuple[int, int]) -> bool:
    steps = max(abs(end[0] - start[0]), abs(end[1] - start[1])) // LINE_STEP
    for index in range(1, steps):
        x = start[0] + (end[0] - start[0]) * index // steps
        y = start[1] + (end[1] - start[1]) * index // steps
        if solid_pixel(course, x, y):
            return False
    return True
