Rows = tuple[str, ...]


def padded(rows: Rows, width: int) -> Rows:
    return tuple(row.ljust(width, ".") for row in rows)


BODY: Rows = (
    "......nnnn......",
    "....nnrrrrnn....",
    "...nrrrrrrrrn...",
    "..nrrWrrrrrrrn..",
    "..nnnnnnnnnnnn..",
    "..ynssssssssny..",
    "..ynsnssssnsny..",
    "..ynsssrrsssny..",
    "..y.nnssssnn.y..",
    ".ynrrrWWWWrrrny.",
    ".snrrWWWWWWrrns.",
    "snnnnnnggnnnnnns",
    "...nrrWWWWrrn...",
    "...nrrrggrrrn...",
    "....nkkngnkkn...",
    "...nkkknnkkkn...",
)
PEGS = "..nnnnnggnnnnn.."
STICK = ".......gg......."
SPRING = "......nwwn......"
COIL = "......wnnw......"
TIP = ".......nn......."
BLANK = "." * 16

MILA: Rows = (*BODY, PEGS, SPRING, COIL, TIP)
MILA_WINDUP: Rows = (BLANK, BLANK, BLANK, *BODY[:15], PEGS, TIP)
MILA_HOP: Rows = (*BODY, PEGS, STICK, SPRING, COIL, SPRING, TIP)
MILA_FLAT: Rows = (
    "......nnnn......",
    "...nnrrrrrrnn...",
    "..nrrrrrrrrrrn..",
    ".nysssnssnsssyn.",
    "nyrrrWWWWWWrrryn",
    "nsrrWWWWWWWWrrsn",
    ".nnnkkkggkkknnn.",
    "....nnnnnnnn....",
)

TRAM_WIDTH = 48
WINDOW_FRAME = "yy" + "n" * 36 + "yy" + "n" * 4
WINDOWS = "yy" + "nwwwwn" * 6 + "yy" + "nwwn"
WHEELS = "." * 4 + "{0}" + "." * 6 + "{0}" + "." * 12 + "{0}" + "." * 6 + "{0}" + "." * 4
TRAM: Rows = (
    "." * 6 + "n" * 36 + "." * 6,
    "." * 4 + "n" + "y" * 38 + "n" + "." * 4,
    "." * 3 + "n" + "y" * 40 + "n" + "." * 3,
    ".." + "n" + "y" * 42 + "n" + "..",
    ".n" + WINDOW_FRAME + "n.",
    ".n" + WINDOWS + "n.",
    ".n" + WINDOWS + "n.",
    ".n" + WINDOWS + "n.",
    ".n" + WINDOW_FRAME + "n.",
    ".n" + "l" * 44 + "n.",
    ".n" + "y" * 43 + "W" + "n.",
    ".n" + "y" * 44 + "n.",
    "." + "n" * 46 + ".",
    WHEELS.format("nggn"),
    WHEELS.format("nkkn"),
    "." * TRAM_WIDTH,
)

VENDOR: Rows = (
    ".......",
    "..nnn..",
    ".nooon.",
    ".nsssn.",
    "..nsn..",
    ".nbbbn.",
    "nbbbbbs",
    ".nbbbn.",
    ".nbbbn.",
    ".nkkkn.",
    ".nk.kn.",
    ".nk.kn.",
    ".nn.nn.",
    ".......",
    ".......",
    ".......",
)
CART_BODY: Rows = (
    "." * 25,
    "." * 25,
    ".nnnnn..nnnnn..nnnnn." + "." * 4,
    "nyyyyynnyyyyynnyyyyyn" + "." * 4,
    "nydyyynnydyyynnydyyyn" + "." * 4,
    "n" * 21 + "....",
    "n" + "p" * 19 + "n" + "....",
    "n" + "pppd" * 4 + "ppp" + "n" + "....",
    "n" + "pppd" * 4 + "ppp" + "n" + "....",
    "n" + "pppd" * 4 + "ppp" + "n" + "....",
    "n" * 21 + "....",
    "..nnnn.........nnnn......",
    "..nddn.........nddn......",
    "..nnnn.........nnnn......",
    "." * 25,
    "." * 25,
)
CART: Rows = tuple(person + cart for person, cart in zip(VENDOR, CART_BODY, strict=True))

GOAT: Rows = (
    "................",
    "............k...",
    "...........kk...",
    "..........nWWn..",
    "..........nWnWWn",
    ".n........nWWWWn",
    ".nW.......nWWnW.",
    "..nnnnnnnnWWWn..",
    "..nWWWdWWWWWWn..",
    "..nWWddWWWWWWn..",
    "..nWWWWWWWWWWn..",
    "...nWWWWWWWWn...",
    "...nk.nk..nk.nk.",
    "...nk.nk..nk.nk.",
    "...nn.nn..nn.nn.",
    "................",
)

SWAN: Rows = (
    "................",
    "...........nn...",
    "..........nWWn..",
    "..........nWnyy.",
    "..........nWn...",
    "..........nWn...",
    ".........nWWn...",
    "..nn....nWWn....",
    ".nWWnnnnWWWn....",
    "nWWWWWWWWWWn....",
    "nWWWWWWWWWWWn...",
    ".nWWWWWWWWWn....",
    "..nnnnnnnnn.....",
    "................",
    "................",
    "................",
)

CHURNS = ("nnnn" + "..") * 5
BARGE: Rows = (
    "." * 8 + "n" * 14 + "." * 42,
    "." * 7 + "n" + "o" * 14 + "n" + "." * 41,
    "." * 6 + "n" + "o" * 16 + "n" + "." * 40,
    "." * 6 + "n" + "b" + "bwwb" * 3 + "bbb" + "n" + "." * 4 + CHURNS + "." * 6,
    "." * 6 + "n" + "b" + "bwwb" * 3 + "bbb" + "n" + "." * 4 + ("nWWn" + "..") * 5 + "." * 6,
    "." * 6 + "n" + "b" * 16 + "n" + "." * 4 + ("nWWn" + "..") * 5 + "." * 6,
    "." * 6 + "n" + "b" * 16 + "n" + "." * 4 + ("nkkn" + "..") * 5 + "." * 6,
    "." * 6 + "n" + "b" * 16 + "n" + "." * 4 + ("nWWn" + "..") * 5 + "." * 6,
    "." + "n" * 61 + "..",
    "n" + "p" * 61 + "n" + ".",
    "n" + "d" * 60 + "n" + "..",
    "n" + "d" * 59 + "n" + "...",
    ".n" + "d" * 57 + "n" + "....",
    "..n" + "d" * 55 + "n" + ".....",
    "..." + "n" * 55 + "......",
    "." * 64,
)

PUNT: Rows = padded(
    (
        "...n",
        "...dn",
        "....d...nnn",
        "....d..nyyyn",
        ".....dnnnnnnn",
        ".....dnsssn",
        "......dnsn",
        "......nsbbbn",
        ".......nbbbn",
        ".......nbbbn",
        "......nkn.nkn......nWWn.nWWn",
        "n" * 31,
        "n" + "p" * 29 + "n",
        ".n" + "d" * 28 + "n",
        ".." + "n" * 28,
        "",
    ),
    32,
)

ROAD_A = "kgggkgggkgggkggg"
ROAD_B = "ggkgggkgggkgggkg"
SEAM = "k" * 16
ROAD_TILE: Rows = (
    ROAD_A,
    ROAD_A,
    SEAM,
    ROAD_B,
    ROAD_B,
    SEAM,
    ROAD_A,
    ROAD_A,
    SEAM,
    ROAD_B,
    ROAD_B,
    SEAM,
    ROAD_A,
    ROAD_A,
    SEAM,
    "nnnnnnnnnnnnnnnn",
)
GRAVEL_A = "ppppdppppppdpppp"
GRAVEL_B = "pppppppdpppppppp"
PATH_TILE: Rows = (
    "elleeleeelleelee",
    "eeeeeeeeeeeeeeee",
    "pppppppppppppppp",
    GRAVEL_A,
    "pppppppppppppppp",
    GRAVEL_B,
    "pppppppppppppppp",
    "pdppppppppppdppp",
    "pppppppppppppppp",
    GRAVEL_A,
    "pppppppppppppppp",
    GRAVEL_B,
    "pppppppppppppppp",
    "pppppppppppppppp",
    "eeeeeeeeeeeeeeee",
    "eleeelleeleeelle",
)
FLAG_A = "gggggggkgggggggk"
FLAG_B = "gggkgggggggkgggg"
QUAY_TILE: Rows = (*(FLAG_A,) * 7, "k" * 16, *(FLAG_B,) * 7, "k" * 16)
DOOR_PANEL = "bbbnddpddpddnbbb"
DOOR_PLAIN = "bbbnddddddddnbbb"
DOOR_MAT = "kgggnrrrrrrngggk"
DOOR_TILE: Rows = (
    "bbbbbnnnnnnbbbbb",
    "bbbbnddddddnbbbb",
    DOOR_PLAIN,
    DOOR_PANEL,
    DOOR_PANEL,
    "bbbndddddyddnbbb",
    DOOR_PANEL,
    DOOR_PANEL,
    DOOR_PLAIN,
    DOOR_PANEL,
    DOOR_PLAIN,
    "kkknnnnnnnnnnkkk",
    "kggggggggggggggk",
    DOOR_MAT,
    DOOR_MAT,
    "k" * 16,
)
DECK_TILE: Rows = (
    "nnnnnnnnnnnnnnnn",
    "kgkgkgkgkgkgkgkg",
    "nnnnnnnnnnnnnnnn",
    *("pppdpppdpppdpppd",) * 10,
    "nnnnnnnnnnnnnnnn",
    "kgkgkgkgkgkgkgkg",
    "nnnnnnnnnnnnnnnn",
)

BOTTLE: Rows = (
    "..nnnn..",
    "..nrrn..",
    "..nWWn..",
    ".nWWWWn.",
    ".nWWWWn.",
    ".nWrrWn.",
    ".nWWWWn.",
    "..nnnn..",
)
HEART: Rows = (
    ".nn..nn.",
    "nrrnnrrn",
    "nrrrrrrn",
    "nrrrrrrn",
    ".nrrrrn.",
    "..nrrn..",
    "...nn...",
    "........",
)
