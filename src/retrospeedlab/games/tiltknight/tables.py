from retrospeedlab.games.tiltknight.board import CENTER_RAMP, LEFT_RAMP, RIGHT_RAMP, Table
from retrospeedlab.games.tiltknight.codes import BUMPER, POST, TARGET, WALL
from retrospeedlab.games.tiltknight.geometry import Circle, Point, Segment, Shape

BUMPER_RADIUS = 7
POST_RADIUS = 3


def bumper(center: Point, index: int) -> Circle:
    return Circle(center, BUMPER_RADIUS, BUMPER, index)


def post(center: Point) -> Circle:
    return Circle(center, POST_RADIUS, POST, 0)


def target(start: Point, end: Point, index: int) -> Segment:
    return Segment(start, end, TARGET, index)


def wall(start: Point, end: Point) -> Segment:
    return Segment(start, end, WALL, 0)


ROOT_CELLAR: tuple[Shape, ...] = (
    bumper((118, 60), 0),
    bumper((150, 76), 1),
    target((150, 30), (162, 30), 0),
    target((100, 122), (108, 112), 1),
    target((178, 104), (184, 116), 2),
    target((140, 116), (148, 124), 3),
    target((66, 128), (72, 118), 4),
)
SCULLERY: tuple[Shape, ...] = (
    bumper((96, 56), 0),
    bumper((124, 44), 1),
    bumper((112, 78), 2),
    target((164, 120), (172, 112), 0),
    target((60, 96), (66, 86), 1),
    target((150, 30), (162, 30), 2),
    target((72, 120), (80, 128), 3),
    target((84, 34), (96, 30), 4),
    target((140, 116), (148, 124), 5),
)
ARMORY: tuple[Shape, ...] = (
    bumper((96, 60), 0),
    bumper((148, 60), 1),
    post((122, 96)),
    target((174, 100), (180, 110), 0),
    target((116, 30), (128, 30), 1),
    target((66, 128), (72, 118), 2),
    target((150, 30), (162, 30), 3),
    target((104, 128), (112, 120), 4),
    target((140, 120), (148, 128), 5),
    target((182, 124), (188, 134), 6),
)
LIBRARY: tuple[Shape, ...] = (
    bumper((94, 60), 0),
    bumper((152, 60), 1),
    bumper((100, 92), 2),
    wall((156, 124), (170, 110)),
    target((64, 112), (70, 102), 0),
    target((150, 30), (162, 30), 1),
    target((138, 128), (146, 136), 2),
    target((84, 34), (96, 30), 3),
    target((180, 96), (186, 108), 4),
    target((100, 124), (108, 116), 5),
    target((66, 134), (72, 124), 6),
)
CLOCK_LOFT: tuple[Shape, ...] = (
    bumper((92, 70), 0),
    bumper((144, 72), 1),
    bumper((122, 50), 2),
    post((100, 110)),
    post((144, 110)),
    target((114, 30), (126, 30), 0),
    target((66, 120), (72, 110), 1),
    target((156, 32), (166, 40), 2),
    target((172, 110), (178, 120), 3),
    target((78, 40), (88, 32), 4),
    target((118, 124), (126, 124), 5),
    target((60, 90), (66, 80), 6),
    target((138, 128), (146, 136), 7),
)
ROOKERY: tuple[Shape, ...] = (
    bumper((100, 56), 0),
    bumper((144, 56), 1),
    bumper((108, 88), 2),
    bumper((140, 88), 3),
    target((118, 120), (126, 120), 0),
    target((178, 60), (184, 70), 1),
    target((66, 128), (72, 118), 2),
    target((116, 30), (128, 30), 3),
    target((172, 118), (178, 128), 4),
    target((84, 34), (96, 30), 5),
    target((150, 30), (162, 30), 6),
    target((96, 132), (104, 124), 7),
)
BELFRY: tuple[Shape, ...] = (
    post((80, 104)),
    post((164, 104)),
    target((66, 128), (72, 118), 0),
    target((118, 124), (126, 124), 1),
    target((172, 118), (178, 128), 2),
)

TABLES = (
    Table("ROOT CELLAR", ROOT_CELLAR, LEFT_RAMP, 0),
    Table("SCULLERY", SCULLERY, RIGHT_RAMP, 0),
    Table("ARMORY", ARMORY, LEFT_RAMP, 1),
    Table("MAP LIBRARY", LIBRARY, CENTER_RAMP, 1),
    Table("CLOCK LOFT", CLOCK_LOFT, RIGHT_RAMP, 2),
    Table("ROOKERY", ROOKERY, LEFT_RAMP, 2),
    Table("THE BELFRY", BELFRY, None, 3),
)
BELFRY_FLOOR = len(TABLES) - 1
FLOOR_NAMES = tuple(table.name for table in TABLES)
