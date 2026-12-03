from retrospeedlab.games.sumspire.blob import JELLY_SKIN, ROYAL_SKIN, Face, Rows, blob

PUFFCAP = (
    (
        "................",
        "................",
        "................",
        ".....kkkkkk.....",
        "...kkooooookk...",
        "..kooyyooyyook..",
        ".kooooyyooooook.",
        ".koyyooooooyyok.",
        ".kkoooooooooookk",
        "..kkkkkkkkkkkkk.",
        "....kmmmmmmmk...",
        "....kmkmmmkmk...",
        "....kmkmmmkmk...",
        "....kmmmkmmmk...",
        "...kmmmmmmmmmk..",
        "...kkkkkkkkkkk..",
    ),
    (
        "................",
        "................",
        "................",
        "................",
        ".....kkkkkk.....",
        "...kkooooookk...",
        "..kooyyooyyook..",
        ".kooooyyooooook.",
        ".kkyyooooooyykk.",
        "..kkkkkkkkkkkk..",
        "....kmmmmmmmk...",
        "....kmkmmmkmk...",
        "....kmkmmmkmk...",
        "....kmmkkkmmk...",
        "...kmmmmmmmmmk..",
        "...kkkkkkkkkkk..",
    ),
)

SCUTTLE = (
    (
        "................",
        "................",
        "................",
        "................",
        "................",
        "......kkkkk.....",
        "....kkbbbbbkk...",
        "...kbbmmbbbbbk..",
        "..kbbmmbbbbbbbk.",
        "..kbbbbbbbbbbkkk",
        "..kbbbbbbbbbkddk",
        "..kbbbbbbbbbkdwk",
        "..ktttttttttkddk",
        "...kkkkkkkkkkkk.",
        "...k.k...k.k....",
        "..k..k..k..k....",
    ),
    (
        "................",
        "................",
        "................",
        "................",
        "................",
        "......kkkkk.....",
        "....kkbbbbbkk...",
        "...kbbmmbbbbbk..",
        "..kbbmmbbbbbbbk.",
        "..kbbbbbbbbbbkkk",
        "..kbbbbbbbbbkddk",
        "..kbbbbbbbbbkdwk",
        "..ktttttttttkddk",
        "...kkkkkkkkkkkk.",
        "....k.k...k.k...",
        "....k..k..k..k..",
    ),
)

BOING = (
    (
        "................",
        "................",
        "................",
        "................",
        "...kkk....kkk...",
        "..kwwkk..kkwwk..",
        "..kwkllkkllkwk..",
        "..kkllllllllkk..",
        ".kllllllllllllk.",
        ".klliillllllllk.",
        ".kllilllllkkllk.",
        ".klllllllkrrkllk",
        "..kllllllkkkllk.",
        "..kkttllllttkk..",
        ".kttkkkkkkkkttk.",
        ".kkkk......kkkk.",
    ),
    (
        "................",
        "...kkk....kkk...",
        "..kwwkk..kkwwk..",
        "..kwkllkkllkwk..",
        "..kkllllllllkk..",
        ".kllllllllllllk.",
        ".klliillllllllk.",
        ".kllilllllkkllk.",
        ".kllllllllkkllk.",
        "..kllllllllllk..",
        "..kkllllllllkk..",
        "...ktkkkkkkktk..",
        "...kt......tk...",
        "..kt........tk..",
        "..kk........kk..",
        "................",
    ),
)

FLITTER = (
    (
        "................",
        ".kk..........kk.",
        "kppk........kppk",
        "kpmpk......kpmpk",
        "kpmmpkkkkkkpmmpk",
        ".kpmpkddddkpmpk.",
        "..kpkdwddwdkpk..",
        "...kkdkddkdkk...",
        "....kddddddk....",
        "....kdrrrrdk....",
        ".....kddddk.....",
        "......kddk......",
        ".......kk.......",
        "................",
        "................",
        "................",
    ),
    (
        "................",
        "................",
        "................",
        "................",
        "....kkkkkkkk....",
        "...kddddddddk...",
        "..kpkdwddwdkpk..",
        ".kpmkdkddkdkmpk.",
        "kpmmpkddddkpmmpk",
        "kpmpkdrrrrdkpmpk",
        "kppk.kddddk.kppk",
        ".kk...kddk...kk.",
        ".......kk.......",
        "................",
        "................",
        "................",
    ),
)

WARDEN = (
    (
        "........................",
        "........kkkkkkkk........",
        "......kkyyyyyyyykk......",
        ".....kyyssssssssyyk.....",
        "....kyssmmmmmmmmssyk....",
        "...kysmmssssssssmmsyk...",
        "...kkkkkkkkkkkkkkkkkk...",
        "..kssskwwkssssskwwksssk.",
        "..ksssskkksssssskkkssssk",
        "..kssssssssssssssssssssk",
        "..kmsssssskkkkssssssssdk",
        "..kmssssskyyyyksssssssdk",
        "..kmssssskykkyksssssssdk",
        "..kmssssskyyyyksssssssdk",
        "..kmsssssskyykssssssssdk",
        "..kmsssssskyykssssssssdk",
        "..kmssssssskkksssssssdk.",
        "..kmsssssssssssssssssdk.",
        "..kssssssssssssssssssdk.",
        "..kddssssssssssssssddddk",
        "..kdddddddddddddddddddk.",
        "..kkdddkkkkkkkkkkdddkk..",
        "...kkkk..........kkkk...",
        "........................",
    ),
    (
        "........................",
        "........................",
        "........kkkkkkkk........",
        "......kkyyyyyyyykk......",
        ".....kyyssssssssyyk.....",
        "....kyssmmmmmmmmssyk....",
        "...kysmmssssssssmmsyk...",
        "...kkkkkkkkkkkkkkkkkk...",
        "..ksssskkksssssskkksssk.",
        "..ksssskwwkssssskwwkssk.",
        "..kmsssssskkkkssssssssdk",
        "..kmssssskyyyyksssssssdk",
        "..kmssssskykkyksssssssdk",
        "..kmssssskyyyyksssssssdk",
        "..kmsssssskyykssssssssdk",
        "..kmsssssskyykssssssssdk",
        "..kmssssssskkksssssssdk.",
        "..kmsssssssssssssssssdk.",
        "..kssssssssssssssssssdk.",
        "..kddssssssssssssssddddk",
        "..kdddddddddddddddddddk.",
        "..kkdddkkkkkkkkkkdddkk..",
        "...kkkk..........kkkk...",
        "........................",
    ),
)

GRUBLING = (
    (
        "................",
        "................",
        "................",
        "......y.y.y.....",
        "......yyyyy.....",
        ".....kkkkkkk....",
        "....kppppppppk..",
        "...kpwkppwkpppk.",
        "...kpkkppkkpppk.",
        "..kpppppppppppk.",
        "..kppprrrrppppk.",
        "..kpppppppppppk.",
        "..kddpppppppddk.",
        "...kddddddddddk.",
        "....kk.kk.kk.k..",
        "................",
    ),
    (
        "................",
        "................",
        "................",
        "................",
        "......y.y.y.....",
        "......yyyyy.....",
        ".....kkkkkkk....",
        "....kppppppppk..",
        "...kpwkppwkpppk.",
        "...kpkkppkkpppk.",
        "..kpppppppppppk.",
        "..kppprrrrppppk.",
        "..kddpppppppddk.",
        "...kddddddddddk.",
        "...kk.kk.kk.kk..",
        "................",
    ),
)

HEART_FULL = (
    ".kk.kk.",
    "krrkrrk",
    "krwrrrk",
    "krrrrrk",
    ".krrrk.",
    "..krk..",
    "...k...",
)
HEART_EMPTY = (
    ".kk.kk.",
    "kddkddk",
    "kdkdkdk",
    "kdkkkdk",
    ".kdkdk.",
    "..kdk..",
    "...k...",
)

SPARKS = (
    (".....mm.", "...mmmmm", "..mmwwmm", ".mmwwmm.", "mmmmmm..", "..mm....", "........", "........"),
    ("........", "...m.m..", "..m.m.m.", "...m.m..", "..m...m.", "........", "........", "........"),
    ("...w....", "...w....", ".wwyww..", "...w....", "...w....", "........", "........", "........"),
    ("........", "...y....", "..yyy...", "...y....", "........", "........", "........", "........"),
    ("..ss....", ".smms...", ".sdds...", "..ss....", "........", "...s....", "........", "........"),
    ("........", "...s....", "..sd....", "........", ".....s..", "........", "........", "........"),
    ("..iiii..", ".i....i.", "i......i", "i......i", "i......i", "i......i", ".i....i.", "..iiii.."),
    ("........", "...ii...", "..i..i..", ".i....i.", ".i....i.", "..i..i..", "...ii...", "........"),
)

GLUB_CANVASES = ((16, 15), (18, 18), (24, 24))
GLUB_EYES = ((1, 2), (2, 3), (2, 3))
GLUB_POSES = ("idle", "squash", "run", "jump", "fall", "lunge", "gulp", "hurt")


def glub_pose(size: int, pose: str, body_size: tuple[int, int]) -> Rows:
    width, height = body_size
    eye_width, eye_height = GLUB_EYES[size]
    shapes = {
        "idle": (width, height, 0, "smile"),
        "squash": (width + 2, height - 1, 0, "smile"),
        "run": (width + 1, height, 1, "smile"),
        "jump": (width - 2, height + 2, 1, "smile"),
        "fall": (width - 1, height + 1, 0, "open"),
        "lunge": (width + 3, height - 2, 2, "smile"),
        "gulp": (width + 2, height, 1, "open"),
        "hurt": (width + 1, height - 1, 0, "hurt"),
    }
    shape_width, shape_height, look, mouth = shapes[pose]
    face = Face(eye_width, eye_height, look, mouth)
    return blob(shape_width, shape_height, GLUB_CANVASES[size], JELLY_SKIN, face)


CROWN = (
    "..y.....y.....y..",
    "..yy...yyy...yy..",
    "..yyy.yyryy.yyy..",
    "..yyyyyyyyyyyyy..",
    "..ynyyyybyyyyny..",
    "..yyyyyyyyyyyyy..",
)
KING_CANVAS = (48, 40)
KING_BODY = (44, 30)
CROWN_LEFT, CROWN_TOP = 15, 6
BROW_LEFT, BROW_TOP = 13, 15
ANGRY_BROWS = (
    "kkk...............kkk",
    "..kkk...........kkk..",
    "....kk.........kk....",
)
FRIGHTENED_BROWS = (
    "....kk.........kk....",
    "..kkk...........kkk..",
    "kkk...............kkk",
)


def overlay(rows: list[list[str]], left: int, top: int, art: Rows) -> None:
    for dy, line in enumerate(art):
        for dx, pixel in enumerate(line):
            if pixel != ".":
                rows[top + dy][left + dx] = pixel


def hoard_king(mouth: str, brows: Rows) -> Rows:
    rows = [list(row) for row in blob(*KING_BODY, KING_CANVAS, ROYAL_SKIN, Face(4, 5, 0, mouth))]
    overlay(rows, CROWN_LEFT, CROWN_TOP, CROWN)
    overlay(rows, BROW_LEFT, BROW_TOP, brows)
    return tuple("".join(row) for row in rows)


KING_FRAMES = (hoard_king("smile", ANGRY_BROWS), hoard_king("open", ANGRY_BROWS), hoard_king("hurt", FRIGHTENED_BROWS))
