from dataclasses import dataclass

from retrospeedlab.games.goose_joust.body import Ledge
from retrospeedlab.games.goose_joust.codes import (
    BELL,
    CHIMNEY,
    CORMORANT,
    CROW,
    CYGNET,
    DRAKE,
    GROUND,
    JACKDAW,
    KEEP,
    PIGEON,
    POND,
    TIDE,
    WATER,
    WIND,
)
from retrospeedlab.games.goose_joust.tuning import ARENA_WIDTH, FLOOR_TOP

Point = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Arena:
    name: str
    hint: str
    piece: int
    floor: int
    ledges: tuple[Ledge, ...]
    spawns: tuple[Point, ...]
    start: Point
    breeds: tuple[int, ...]
    roster: int
    crowd: int
    spawn_gap: int


def ledges(*spans: tuple[int, int, int]) -> tuple[Ledge, ...]:
    return tuple(Ledge(left, top, width, 0) for left, top, width in spans)


FLOOR = (0, FLOOR_TOP, ARENA_WIDTH)

MILLPOND = Arena(
    "THE MILLPOND",
    "LILY PADS FLOAT. THE POND DOES NOT.",
    POND,
    WATER,
    ledges((200, 188, 112), (36, 136, 48), (172, 136, 48), (100, 88, 56), (224, 56, 64)),
    ((128, 88), (16, 56), (60, 136), (196, 136)),
    (20, 188),
    (DRAKE,),
    6,
    2,
    150,
)
BELFRY = Arena(
    "THE BELFRY",
    "MIND THE BELL. WHEN IT TOLLS, THEY FALL.",
    BELL,
    GROUND,
    ledges(FLOOR, (0, 152, 60), (196, 152, 60), (0, 76, 44), (212, 76, 44), (96, 170, 64)),
    ((22, 76), (234, 76), (30, 152), (226, 152)),
    (128, FLOOR_TOP),
    (JACKDAW,),
    12,
    3,
    130,
)
WINDMILL = Arena(
    "WINDMILL HILL",
    "THE GALE SHOVES ANYTHING WITH WINGS.",
    WIND,
    GROUND,
    ledges(FLOOR, (20, 176, 36), (200, 176, 36), (92, 132, 72), (0, 94, 40), (216, 94, 40), (108, 54, 40)),
    ((128, 132), (20, 94), (236, 94), (128, 54)),
    (128, FLOOR_TOP),
    (PIGEON,),
    8,
    4,
    110,
)
CHIMNEYS = Arena(
    "CHIMNEY ROW",
    "WARM SMOKE LIFTS. THE FORGE SPITS.",
    CHIMNEY,
    GROUND,
    ledges(
        FLOOR, (0, 168, 64), (78, 186, 52), (144, 154, 56), (212, 176, 44), (36, 118, 16), (180, 98, 16), (98, 66, 60)
    ),
    ((128, 66), (24, 168), (232, 176), (172, 154)),
    (40, 168),
    (CROW,),
    13,
    3,
    130,
)
FLOODGATE = Arena(
    "THE FLOODGATE",
    "THE TIDE CLIMBS. LOW POSTS DROWN.",
    TIDE,
    WATER,
    ledges((12, 184, 36), (208, 184, 36), (96, 150, 64), (0, 104, 44), (212, 104, 44), (88, 62, 80)),
    ((128, 62), (22, 104), (234, 104), (128, 150)),
    (128, 150),
    (CORMORANT,),
    13,
    3,
    130,
)
SWAN_KEEP = Arena(
    "SWAN KEEP",
    "LAND ON HER BACK. EIGHT TIMES.",
    KEEP,
    WATER,
    ledges((0, 176, 64), (192, 176, 64), (96, 140, 64), (8, 98, 40), (208, 98, 40)),
    ((128, 140), (28, 98), (228, 98)),
    (128, 140),
    (CYGNET,),
    2,
    2,
    240,
)
ARENAS = (MILLPOND, BELFRY, WINDMILL, CHIMNEYS, FLOODGATE, SWAN_KEEP)
LAST_ARENA = len(ARENAS) - 1
ARENA_NAMES = tuple(arena.name for arena in ARENAS)
