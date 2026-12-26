from retrospeedlab.games.saltskid.art import FACE, Rows

BLANK = "." * 16
HEAD = (
    BLANK,
    ".....nnnnnn.....",
    "....nHHHHHHn....",
    "...nHGGHHGGHn...",
    "...nHssssssHn...",
    "...nsgssssgsn...",
    "...nssssssssn...",
    "....nssmmssn....",
)
EYES_DOWN = ("...nssssssssn...", "...nsgssssgsn...")
EYES_SHUT = ("...nsggssggsn...", "...nssssssssn...")
ARMS_DOWN = (
    ".....nTTTTn.....",
    "....nBBBBBBn....",
    "...nBnBBBBnBn...",
    "...nsnBBBBnsn...",
    "....nnBBBBnn....",
)
ARMS_POINT = (
    ".....nTTTTn.....",
    "....nBBBBBBnnnn.",
    "...nBnBBBBBBBBsn",
    "...nsnBBBBnnnnn.",
    "....nnBBBBnn....",
)
STAND = (".....nLnnLn.....", ".....nLnnLn.....", "....nnn..nnn....")
STRIDE = (".....nLnnLn.....", "....nLn..nLn....", "...nnn....nnn...")
TOGETHER = (".....nLLLLn.....", "......nLLn......", ".....nnnnnn.....")
CROSSED = ("..nnLLLLLLLLnn..", ".nLLLLLLLLLLLLn.", "..nnnnnnnnnnnn..")
HANDS_UP = (
    ".nsnssssssssnsn.",
    "..nBnssmmssnBn..",
    "..nBnnTTTTnnBn..",
    "...nnBBBBBBnn...",
    "....nBBBBBBn....",
    "....nBBBBBBn....",
    "....nnBBBBnn....",
)
LAP = ("....nBBBBBBnsn..", "....nnBBBBnn....")
NEEDLE_UP = (".....nTTTTn.sn..", "....nBBBBBBnBn..", "....nBBBBBBn....", "....nnBBBBnn....")


def dressed(rows: Rows, swaps: str) -> Rows:
    table = str.maketrans(dict(zip("HGsgmTBL", swaps, strict=True)))
    return tuple(row.translate(table) for row in rows)


def faced(eyes: Rows, mouth: str) -> Rows:
    return (*HEAD[:5], *eyes, HEAD[7].replace("mm", mouth))


def body(eyes: Rows, mouth: str, arms: Rows, legs: Rows) -> Rows:
    return (*faced(eyes, mouth), *arms, *legs)


LOOK = HEAD[5:7]
STANDING = body(LOOK, "nn", ARMS_DOWN, STAND)
SEATED = (BLANK, BLANK, BLANK, *faced(LOOK, "nn")[1:], *ARMS_DOWN[:2], *LAP[:1], *CROSSED)
STITCHING = (BLANK, BLANK, BLANK, *faced(LOOK, "nn")[1:], *NEEDLE_UP[:3], *CROSSED)
CHEERING = (*HEAD[:6], *HANDS_UP, *STAND)
PELL_LOOK, ROSA_LOOK, MARSHAL_LOOK = "tksnnkod", "bbsnnwpd", "yyannydn"
LAUGH, CHUCKLE = body(EYES_SHUT, "rr", ARMS_POINT, STAND), body(EYES_SHUT, "wr", ARMS_POINT, STAND)
DOWN = body(EYES_DOWN, "nn", ARMS_DOWN, STAND)
PELL_FRAMES = (STANDING, body(EYES_SHUT, "nn", ARMS_DOWN, STAND), body(LOOK, "nn", ARMS_DOWN, STRIDE))
PELL_ROWS = tuple(
    dressed(rows, PELL_LOOK)
    for rows in (*PELL_FRAMES, body(LOOK, "nn", ARMS_DOWN, TOGETHER), SEATED, STITCHING, CHEERING, DOWN)
)
ROSA_ROWS = tuple(
    dressed(rows, ROSA_LOOK) for rows in (STANDING, body(EYES_SHUT, "rr", ARMS_DOWN, STAND), DOWN, CHEERING)
)
CROWN = ("....y.y..y.y....", ".....nyyyyn.....")
MARSHAL_FRAMES = (body(LOOK, "ww", ARMS_DOWN, STAND), body(LOOK, "ww", ARMS_DOWN, STRIDE))
MARSHAL_ROWS = tuple(dressed((*CROWN, *rows[2:]), MARSHAL_LOOK) for rows in (*MARSHAL_FRAMES, LAUGH, CHUCKLE))
GOGGLES_UP = ("...nnkknnkknn...", "..nhnkknnkknhn..", "..nhhhhhhhhhhn..")
BARE_EYES = ("..nhsssssssshn..", "..nhsnssssnshn..", "..nhpssssssphn..")
LOWERED = ("..nhsssssssshn..", "..nhsssssssshn..", "..nhsnssssnshn..")


def hooded(eyes: Rows) -> Rows:
    return tuple(
        row.translate(str.maketrans({"h": "t", "c": "k"})) for row in (*FACE[:3], *GOGGLES_UP, *eyes, *FACE[9:])
    )


PELL_BARE, PELL_DOWNCAST = hooded(BARE_EYES), hooded(LOWERED)
NOTE = ("...nn...", "...nyn..", "...nyyn.", "...ny.n.", ".nnny...", "nyyyn...", "nyyn....", ".nn.....")
HEART = ("........", ".nn.nn..", "nrrnrrn.", "nrrrrrn.", "nrrrrrn.", ".nrrrn..", "..nrn...", "...n....")
