from dataclasses import dataclass

from retrospeedlab.games.comet_courier.tuning import ROWS

DUSK, NEON, FORGE, SKY, STORM, FURNACE = range(6)

Segment = tuple[str, ...]


@dataclass(slots=True, frozen=True)
class StageMap:
    name: str
    tagline: str
    theme: int
    segments: tuple[Segment, ...]


OPEN = "........................"
GROUND = "########################"
FLOOR = (GROUND, GROUND)


def sky_rows(count: int) -> Segment:
    return (OPEN,) * count


ROOFTOP_RUN = StageMap(
    "ROOFTOP RUN",
    "BOLTBUGS ON THE ROOF. STOMP THEM.",
    DUSK,
    (
        sky_rows(6)
        + (
            "...........***..........",
            "..........*...*.........",
            OPEN,
            OPEN,
            ".P..........XX.......w..",
        )
        + FLOOR,
        sky_rows(6)
        + (
            "............*.*.*.......",
            OPEN,
            ".......########.........",
            ".......########.........",
            "...w...########.....w...",
            "####...########..#######",
            "####...########..#######",
        ),
        sky_rows(8)
        + (
            "...##################...",
            "...##################...",
            "....*..*...*...*..*.....",
            "###..w..w...w..w..w..###",
            GROUND,
        ),
        sky_rows(4)
        + (
            "....*.*.*.*.*.*.*.*.*.*.",
            "...=====================",
            OPEN,
            OPEN,
            OPEN,
            OPEN,
            "......w......w......w...",
        )
        + FLOOR,
        sky_rows(4)
        + (
            "*.*.*...................",
            "=========...............",
            OPEN,
            OPEN,
            "...............w........",
            ".........XXX..XXXX......",
            ".......XXXXX............",
            "#######XXXXX.......#####",
            "#######XXXXX.......#####",
        ),
        sky_rows(7)
        + (
            "......##########........",
            "......##########........",
            OPEN,
            ".C......*.*.*.*....w....",
        )
        + FLOOR,
        sky_rows(3)
        + (
            "...............*.*.*....",
            OPEN,
            "..........##############",
            "..........##############",
            "..........##############",
            "..========##############",
            "..........R*.*.*.*.*.*.R",
            "..........R............R",
        )
        + FLOOR,
        sky_rows(3)
        + (
            "..*.*...................",
            OPEN,
            "########................",
            "########.......*.*.*....",
            "########................",
            "########................",
            OPEN,
            ".............w.......w..",
        )
        + FLOOR,
        sky_rows(6)
        + (
            "......*.....*.....*.....",
            OPEN,
            OPEN,
            ".....w.....w.....w......",
            ".....##....##....##.....",
            "##...##....##....##...##",
            "##...##....##....##...##",
        ),
        sky_rows(5)
        + (
            "......*.......*.......*.",
            OPEN,
            OPEN,
            ".....##.......##........",
            ".....##.......##........",
            ".....##...w...##..w.....",
        )
        + FLOOR,
        sky_rows(3)
        + (
            "..................*.*...",
            OPEN,
            ".................######.",
            ".................######.",
            "..........#####..######.",
            "..........#####..######.",
            "..######..#####..######.",
            "..######..#####..######.",
            "..######..#####..######.",
            "..######..#####..######.",
        ),
        sky_rows(8)
        + (
            "...*.*.*................",
            OPEN,
            "..............M.........",
        )
        + FLOOR,
    ),
)

NOODLE_ROW = StageMap(
    "NOODLE ROW",
    "MIND THE GAPS BETWEEN THE STALLS",
    NEON,
    (
        sky_rows(6)
        + (
            "............*.*.*.......",
            OPEN,
            OPEN,
            OPEN,
            ".P......................",
            "##########.......#######",
            GROUND,
        ),
        sky_rows(5)
        + (
            "........*.*.*.*.*.......",
            OPEN,
            OPEN,
            "............h...........",
            OPEN,
            OPEN,
            "#####..........#########",
            GROUND,
        ),
        sky_rows(6)
        + (
            "..........*.*.*.........",
            OPEN,
            "........h......h........",
            OPEN,
            "...w....................",
            "######..............####",
            "######..............####",
        ),
        sky_rows(3)
        + (
            "..*.*.*.*.*.*...........",
            ".=============..........",
            OPEN,
            OPEN,
            "....................h...",
            OPEN,
            "..........XX............",
            "...w......XX.....w......",
        )
        + FLOOR,
        sky_rows(6)
        + (
            "========================",
            OPEN,
            "......h.......h.........",
            OPEN,
            "..w..........*.*.*....w.",
        )
        + FLOOR,
        sky_rows(7)
        + (
            "...........h............",
            OPEN,
            ".......XXX......XXX.....",
            ".C......................",
            "#####..................#",
            "#####..................#",
        ),
        sky_rows(3)
        + (
            "..................*.....",
            "..................R.....",
            "..............===.R.....",
            "..................R.....",
            "..................R.....",
            "..........===.....R.....",
            "..................R.....",
            "..................R.....",
        )
        + FLOOR,
        sky_rows(3)
        + (
            "..................*.*...",
            "......................##",
            OPEN,
            "..............####......",
            OPEN,
            "......####..............",
            OPEN,
            OPEN,
            "###.....................",
            "###.....................",
        ),
        sky_rows(4)
        + (
            "######..................",
            OPEN,
            OPEN,
            "........*.*.*...........",
            OPEN,
            OPEN,
            "..................w.....",
            "........################",
            "........################",
        ),
        sky_rows(8)
        + (
            "......h..h..h..h..h.....",
            OPEN,
            OPEN,
            "####................####",
            "####................####",
        ),
        sky_rows(4)
        + (
            ".......*.*.*............",
            OPEN,
            OPEN,
            ".......w..........w.....",
            "......=====......=====..",
            OPEN,
            OPEN,
            "###.....................",
            "###.....................",
        ),
        sky_rows(7)
        + (
            "..*.*.*.................",
            OPEN,
            OPEN,
            "...............M........",
        )
        + FLOOR,
    ),
)

FORGE_WORKS = StageMap(
    "FORGE WORKS",
    "ROCK BREAKS IF YOU RUN HOT ENOUGH",
    FORGE,
    (
        sky_rows(3)
        + (
            "....................R...",
            "....................R...",
            "....................R...",
            ".................===R...",
            "....................R...",
            "..............===...R...",
            "..........*.*.*.....R...",
            ".P..................R...",
        )
        + FLOOR,
        sky_rows(7)
        + (
            "..........##########....",
            OPEN,
            OPEN,
            "..w.....^^.....^^^^^^...",
        )
        + FLOOR,
        sky_rows(6)
        + (
            "........RRR.....RRR.....",
            OPEN,
            OPEN,
            OPEN,
            "...w.........w......w...",
            "#####^^^^####^^^^#######",
            GROUND,
        ),
        sky_rows(3)
        + (
            "........*.*.*...........",
            OPEN,
            "......############......",
            "......############......",
            "......############......",
            "..===.############......",
            "......R..*.*.*...R......",
            ".C....R..........R......",
        )
        + FLOOR,
        sky_rows(5)
        + (
            "...........*.*.*........",
            OPEN,
            "..........h......h......",
            OPEN,
            "......XXX.......XXX.....",
            OPEN,
            "#####...............####",
            "#####...............####",
        ),
        sky_rows(6)
        + (
            "........*.*.*.*.*.......",
            OPEN,
            OPEN,
            "....R...R...R...R...R...",
            "....R...R...R...R...R...",
        )
        + FLOOR,
        sky_rows(6)
        + (
            "....##########..........",
            OPEN,
            OPEN,
            OPEN,
            "..w...^^^...w....^^^....",
        )
        + FLOOR,
        sky_rows(3)
        + (
            "....*.*.*.*.*.*.*.*.....",
            OPEN,
            "..####################..",
            "..####################..",
            "..####################..",
            "==####################..",
            "......R.....R.....R.....",
            "......R.....R.....R.....",
        )
        + FLOOR,
        sky_rows(5)
        + (
            "..........*.*.*.........",
            OPEN,
            ".........h......h.......",
            OPEN,
            ".....XXX.........XXX....",
            OPEN,
            "###^^^^^^^^^^^^^^^^^^###",
            GROUND,
        ),
        (
            OPEN,
            OPEN,
            "............*...........",
            "............#...........",
            "............#...........",
            ".......===..#...........",
            "............#...........",
            "............R...........",
            "...===......R...........",
            "............R...........",
            "............R.....w.....",
        )
        + FLOOR,
        sky_rows(7)
        + (
            ".........*.*.*..........",
            OPEN,
            "...................R....",
            "...w..........w....R....",
        )
        + FLOOR,
        sky_rows(10) + ("....^^......w.....M.....",) + FLOOR,
    ),
)

SKY_CABLES = StageMap(
    "SKY CABLES",
    "SPRINGS, ORBS AND WALL KICKS",
    SKY,
    (
        (
            OPEN,
            OPEN,
            "...............*.*.*....",
            OPEN,
            "..............##########",
            "..............##########",
            "..............##########",
            "..............##########",
            "..............##########",
            "..............##########",
            ".P............##########",
            "#########s##############",
            GROUND,
        ),
        sky_rows(4) + ("####.....o.....o....####",) + ("####................####",) * 8,
        (
            OPEN,
            "...........*.*.*........",
            OPEN,
            "........################",
        )
        + ("####....################",) * 7
        + ("####ssss################", GROUND),
        (
            OPEN,
            OPEN,
            OPEN,
            "####....................",
            OPEN,
            "........h...............",
            "......=====......====...",
            "...................w....",
            "............====........",
        )
        + sky_rows(4),
        (
            OPEN,
            "...........#............",
            "...........#............",
            "...........#.....*.*....",
            "...........#............",
            "........o..#............",
            "====.......#.=========..",
            "......#....#............",
            "......#....#............",
            "......#====#............",
            "......#....#............",
            "......#....#............",
            "......#....#............",
        ),
        sky_rows(4)
        + (
            ".........h..............",
            OPEN,
            OPEN,
            "...........*.*.*........",
            OPEN,
            OPEN,
            OPEN,
            "##..s.......s.......####",
            "##..#.......#.......####",
        ),
        sky_rows(3)
        + (
            "..............o.........",
            OPEN,
            "..................R.....",
            "..................R.....",
            "..................R.....",
            "..................R.....",
            "..................R.....",
            ".C................R.....",
        )
        + FLOOR,
        (OPEN,) + ("............############",) * 10 + ("##########s#############", GROUND),
        ("..*.*.*.................",)
        + ("##########..............",) * 4
        + ("##########...h..........",)
        + ("##########..............",) * 3
        + ("##########.....======...",)
        + ("##########..............",) * 3,
        sky_rows(6)
        + (
            "...o.....o.....o........",
            OPEN,
            OPEN,
            "...................=====",
        )
        + sky_rows(3),
        sky_rows(5)
        + (
            ".........*.*.*..........",
            OPEN,
            "......w..........w......",
            "=====.====.......====...",
        )
        + sky_rows(2)
        + ("....................####", "....................####"),
        sky_rows(10) + ("..........w.......M.....",) + FLOOR,
    ),
)

STORM_SPIRE = StageMap(
    "STORM SPIRE",
    "SPARKPOTS SPIT. KEEP MOVING.",
    STORM,
    (
        sky_rows(7)
        + (
            "..........*.*.*.........",
            OPEN,
            OPEN,
            ".P........w.........t...",
        )
        + FLOOR,
        sky_rows(4)
        + (
            "...............t........",
            "..............####......",
            "........o...............",
            OPEN,
            OPEN,
            OPEN,
            OPEN,
            "####^^^^^^^^^^^^^^^#####",
            GROUND,
        ),
        sky_rows(6)
        + (
            ".........R.......R......",
            ".........R.......R......",
            ".....===.R...===.R......",
            ".........R.......R......",
            ".........R.......R...t..",
        )
        + FLOOR,
        (
            OPEN,
            OPEN,
            "..................t.....",
            "................########",
            OPEN,
            "..........====..........",
            OPEN,
            "............*.*.........",
            "....====................",
            OPEN,
            OPEN,
            "###.....................",
            "###.....................",
        ),
        (
            OPEN,
            OPEN,
            "......w.........w.......",
            "========....============",
            OPEN,
            "..........h.............",
        )
        + sky_rows(7),
        sky_rows(5)
        + (
            "====....................",
            OPEN,
            OPEN,
            ".....====...............",
            OPEN,
            "...........C.......t....",
            "..........##############",
            "..........##############",
        ),
        sky_rows(4)
        + (
            "....t...................",
            "...####.......t.........",
            ".............###........",
            OPEN,
            OPEN,
            OPEN,
            OPEN,
            "#s####^^^^^^^^^^^^^^####",
            GROUND,
        ),
        sky_rows(3)
        + (
            "..........*.*.*.........",
            OPEN,
            ".......=======..........",
            "......R.......R.......R.",
            "......R.......R.......R.",
            "......R.......R.......R.",
            "......R.......R.......R.",
            "...w..R.......R...t...R.",
        )
        + FLOOR,
        sky_rows(4)
        + (
            "........h.....h.........",
            OPEN,
            ".....h.....h.....h......",
            OPEN,
            OPEN,
            OPEN,
            OPEN,
            "###....................#",
            "###....................#",
        ),
        (
            OPEN,
            "................t.......",
            "............############",
            "............############",
            "............############",
            "........===.############",
            "............############",
            "............############",
            "....===.....############",
            "............############",
            "............############",
        )
        + FLOOR,
        (OPEN, OPEN)
        + ("######..................",) * 4
        + ("######..====............",)
        + ("######..................",) * 3
        + (
            "######..........w.......",
            "######........##########",
            "######........##########",
        ),
        sky_rows(7)
        + (
            ".........R..............",
            ".....===.R..............",
            ".........R..............",
            ".........R.........M....",
        )
        + FLOOR,
    ),
)

IRONMAW_ARENA = StageMap(
    "THE FURNACE",
    "IRONMAW WANTS YOUR PARCEL",
    FURNACE,
    (
        (GROUND,)
        + ("#......................#",) * 7
        + (
            "#..===............===..#",
            "#......................#",
            "#P.................B...#",
        )
        + FLOOR,
    ),
)

ROADS = (ROOFTOP_RUN, NOODLE_ROW, FORGE_WORKS, SKY_CABLES, STORM_SPIRE)
UNMARKED = str.maketrans("PCM", "...")
CHECKPOINT_ROW = ROWS - 3


def piece(road: StageMap, first: int, count: int) -> Segment:
    segments = road.segments[first : first + count]
    return tuple("".join(segment[row] for segment in segments).translate(UNMARKED) for row in range(len(segments[0])))


def extended(road: StageMap, before: int, reprise: tuple[Segment, ...]) -> StageMap:
    first, *rest = reprise
    checkpoint = tuple("C" + line[1:] if row == CHECKPOINT_ROW else line for row, line in enumerate(first))
    kept = tuple(tuple(line.replace("C", ".") for line in segment) for segment in road.segments)
    return StageMap(road.name, road.tagline, road.theme, (*kept[:before], checkpoint, *rest, *kept[before:]))


STAGE_MAPS = (
    extended(
        ROOFTOP_RUN,
        9,
        (
            piece(ROOFTOP_RUN, 0, 1),
            piece(ROOFTOP_RUN, 4, 1),
            piece(ROOFTOP_RUN, 5, 1),
            piece(ROOFTOP_RUN, 1, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(ROOFTOP_RUN, 1, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(ROOFTOP_RUN, 6, 2),
            piece(ROOFTOP_RUN, 8, 1),
            piece(ROOFTOP_RUN, 6, 2),
            piece(ROOFTOP_RUN, 8, 1),
            piece(ROOFTOP_RUN, 2, 1),
            piece(ROOFTOP_RUN, 2, 1),
        ),
    ),
    extended(
        NOODLE_ROW,
        10,
        (
            piece(NOODLE_ROW, 0, 1),
            piece(NOODLE_ROW, 1, 1),
            piece(NOODLE_ROW, 5, 1),
            piece(NOODLE_ROW, 6, 1),
            piece(NOODLE_ROW, 7, 2),
            piece(ROOFTOP_RUN, 0, 1),
            piece(ROOFTOP_RUN, 4, 1),
            piece(ROOFTOP_RUN, 5, 1),
            piece(ROOFTOP_RUN, 1, 1),
            piece(ROOFTOP_RUN, 9, 3),
            piece(NOODLE_ROW, 2, 1),
            piece(NOODLE_ROW, 3, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(ROOFTOP_RUN, 6, 2),
            piece(ROOFTOP_RUN, 8, 1),
            piece(NOODLE_ROW, 4, 1),
            piece(NOODLE_ROW, 9, 1),
            piece(NOODLE_ROW, 4, 1),
            piece(NOODLE_ROW, 9, 1),
            piece(ROOFTOP_RUN, 2, 1),
        ),
    ),
    extended(
        FORGE_WORKS,
        11,
        (
            piece(NOODLE_ROW, 0, 1),
            piece(FORGE_WORKS, 1, 1),
            piece(FORGE_WORKS, 3, 1),
            piece(NOODLE_ROW, 1, 1),
            piece(NOODLE_ROW, 5, 1),
            piece(NOODLE_ROW, 6, 1),
            piece(NOODLE_ROW, 7, 2),
            piece(FORGE_WORKS, 0, 1),
            piece(FORGE_WORKS, 4, 1),
            piece(FORGE_WORKS, 5, 1),
            piece(FORGE_WORKS, 6, 2),
            piece(FORGE_WORKS, 8, 1),
            piece(FORGE_WORKS, 9, 1),
            piece(FORGE_WORKS, 10, 1),
            piece(NOODLE_ROW, 10, 2),
            piece(NOODLE_ROW, 2, 1),
            piece(NOODLE_ROW, 3, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(FORGE_WORKS, 2, 1),
            piece(NOODLE_ROW, 4, 1),
            piece(NOODLE_ROW, 9, 1),
            piece(ROOFTOP_RUN, 2, 1),
        ),
    ),
    extended(
        SKY_CABLES,
        11,
        (
            piece(FORGE_WORKS, 1, 1),
            piece(FORGE_WORKS, 3, 1),
            piece(FORGE_WORKS, 11, 1),
            piece(FORGE_WORKS, 0, 1),
            piece(FORGE_WORKS, 4, 1),
            piece(FORGE_WORKS, 5, 1),
            piece(FORGE_WORKS, 6, 2),
            piece(FORGE_WORKS, 8, 1),
            piece(FORGE_WORKS, 9, 1),
            piece(FORGE_WORKS, 10, 1),
            piece(NOODLE_ROW, 10, 2),
            piece(ROOFTOP_RUN, 1, 1),
            piece(SKY_CABLES, 6, 1),
            piece(NOODLE_ROW, 2, 1),
            piece(NOODLE_ROW, 3, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(ROOFTOP_RUN, 6, 2),
            piece(ROOFTOP_RUN, 8, 1),
            piece(FORGE_WORKS, 2, 1),
            piece(NOODLE_ROW, 4, 1),
            piece(NOODLE_ROW, 9, 1),
            piece(ROOFTOP_RUN, 2, 1),
        ),
    ),
    extended(
        STORM_SPIRE,
        11,
        (
            piece(NOODLE_ROW, 5, 1),
            piece(FORGE_WORKS, 8, 1),
            piece(FORGE_WORKS, 10, 1),
            piece(NOODLE_ROW, 10, 2),
            piece(SKY_CABLES, 6, 1),
            piece(STORM_SPIRE, 0, 1),
            piece(STORM_SPIRE, 1, 1),
            piece(FORGE_WORKS, 4, 1),
            piece(FORGE_WORKS, 5, 1),
            piece(FORGE_WORKS, 6, 2),
            piece(STORM_SPIRE, 6, 1),
            piece(NOODLE_ROW, 2, 1),
            piece(NOODLE_ROW, 3, 1),
            piece(ROOFTOP_RUN, 3, 1),
            piece(ROOFTOP_RUN, 8, 1),
            piece(STORM_SPIRE, 2, 1),
            piece(FORGE_WORKS, 2, 1),
            piece(NOODLE_ROW, 4, 1),
            piece(NOODLE_ROW, 9, 1),
            piece(ROOFTOP_RUN, 2, 1),
            piece(STORM_SPIRE, 3, 3),
            piece(STORM_SPIRE, 7, 1),
            piece(STORM_SPIRE, 8, 1),
        ),
    ),
    IRONMAW_ARENA,
)
