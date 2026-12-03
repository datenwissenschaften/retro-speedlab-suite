from retrospeedlab.games.milkhop.lanes import District, bridge, canal, district, path, road

QUIET = "." * 20
FINALE_NAME = "MARKET DRAWBRIDGE"

CREAMERY_ROW = district(
    "CREAMERY ROW",
    (
        path(QUIET, 0),
        road("CC.......CC..........", 10),
        road("..b........b.......b.....", -16),
        path(QUIET, 0),
        canal("BBBB....BBBB.....BBBB....", 8),
        canal("PP...PP.....PP...PP....", -10),
        path(QUIET, 0),
        road("TTT..........TTT.........", 14),
        road("CC......CC.........", -12),
        path(QUIET, 0),
        road(".b........b......", 20),
    ),
    (3, 12, 2, 13, 5, 10, 1, 14, 4, 11),
)
TRAMLINE_BEND = district(
    "TRAMLINE BEND",
    (
        road("TTT........TTT.......", -16),
        road("..b.....b........b...", 24),
        path(QUIET, 0),
        road("TTTTTT.........TTT........", 12),
        road("CC....CC.......CC......", -18),
        path(QUIET, 0),
        canal("BBBB...BBBB...BBBB.....", -10),
        path(QUIET, 0),
        road("TTT.......TTT..........", 20),
        road(".b.....b.....b.........", -28),
        path(QUIET, 0),
    ),
    (13, 2, 11, 4, 14, 1, 9, 3, 12, 6, 15, 0),
)
SWAN_REACH = district(
    "SWAN REACH",
    (
        canal("BBBB.....BBBB....BBBB....", 10),
        path("s............s........", 5),
        canal("PP....PP...PP.....PP...", -14),
        canal("BBBBBBBB.....BBBB......", 8),
        path(".s..........s.......s...", -6),
        canal("PP...PP....PP....", 12),
        canal("BBBB.....BBBB.....", -9),
        path("s.........s.........", 4),
        road("CC.......CC.......", 14),
        road("..b.......b.....b......", -20),
        path(QUIET, 0),
    ),
    (1, 12, 4, 14, 2, 9, 13, 3, 10, 0, 6, 15),
)
LOCKGATE_WALK = district(
    "LOCKGATE WALK",
    (
        path(".s..........s.......", 6),
        canal("PP....PP....PP.....", 16),
        canal("PP...PP.....PP...PP....", -12),
        road("TTT......TTT........", 18),
        path(QUIET, 0),
        canal("BBBB...PP....BBBB.....", -12),
        road("CC....CC....b........", 20),
        canal("PP.....PP....PP....", 14),
        path("s.........s.........", -5),
        road(".b....b........b.....", -26),
        road("TTT..........TTT......", 14),
    ),
    (14, 3, 10, 1, 12, 5, 15, 2, 11, 7, 0, 13),
)
BELLTOWER_SQUARE = district(
    "BELLTOWER SQUARE",
    (
        road("TTT.....TTT........", 18),
        road("CC....CC.....CC.....", -20),
        road(".b...b.......b....", 28),
        path("s...........s.......", -6),
        canal("BBBB....BBBB....PP....", 12),
        canal("PP....PP.....PP....", -16),
        path(QUIET, 0),
        road("TTTTTT........TTT.......", -14),
        road("..b....b.....b........", 30),
        road("CC.....CC.........", -18),
        path(QUIET, 0),
    ),
    (2, 14, 5, 0, 11, 3, 13, 1, 10, 15, 4, 9),
)
LANTERN_DOCKS = district(
    "LANTERN DOCKS",
    (
        canal("PP....PP....PP......", -16),
        canal("BBBB.....BBBB....", 14),
        road("TTT.......TTT.....", -22),
        path("s.......s........s....", 7),
        canal("PP...PP.....PP.....", 18),
        canal("BBBB....PP....BBBB....", -14),
        road(".b....b......b.....", 32),
        path(QUIET, 0),
        road("TTT......TTT.......", 20),
        road("CC....CC.....CC....", -22),
        road("..b.....b.......", 28),
    ),
    (12, 1, 9, 15, 3, 13, 0, 10, 4, 14, 8, 2),
)
MARKET_DRAWBRIDGE = district(
    FINALE_NAME,
    (
        road("TTT.......TTT.........", -20),
        path("s........s..........", 6),
        canal("BBBB....BBBB....", 14),
        bridge("....====........====....", 150, 90),
        canal("PP....PP.....PP....", -16),
        path(QUIET, 0),
        road("TTTTTT.........TTT......", 16),
        canal("BBBB.....PP.......", -12),
        bridge("========..........", 120, 100),
        canal("PP...PP.....PP.....", 18),
        road(".b.....b.......b....", -26),
    ),
    (7, 1, 14, 3, 12, 0, 15, 7),
)

CAMPAIGN: tuple[District, ...] = (
    CREAMERY_ROW,
    TRAMLINE_BEND,
    SWAN_REACH,
    LOCKGATE_WALK,
    BELLTOWER_SQUARE,
    LANTERN_DOCKS,
    MARKET_DRAWBRIDGE,
)
DISTRICT_NAMES = tuple(each.name for each in CAMPAIGN)
FINALE_DISTRICT = len(CAMPAIGN) - 1
