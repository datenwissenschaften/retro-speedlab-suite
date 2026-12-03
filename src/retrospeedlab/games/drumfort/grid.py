LANES = 5
COLUMNS = 9
TILE_WIDTH = 24
LANE_HEIGHT = 36
GRID_LEFT = 28
GRID_TOP = 44
GRID_RIGHT = GRID_LEFT + COLUMNS * TILE_WIDTH
GRID_BOTTOM = GRID_TOP + LANES * LANE_HEIGHT
FOOT = 30


def column_left(column: int) -> int:
    return GRID_LEFT + column * TILE_WIDTH


def column_center(column: int) -> int:
    return column_left(column) + TILE_WIDTH // 2


def lane_top(lane: int) -> int:
    return GRID_TOP + lane * LANE_HEIGHT


def lane_foot(lane: int) -> int:
    return lane_top(lane) + FOOT


def column_at(x: int) -> int:
    return (x - GRID_LEFT) // TILE_WIDTH


def on_grid(column: int) -> bool:
    return 0 <= column < COLUMNS
