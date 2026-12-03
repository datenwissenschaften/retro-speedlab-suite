Rows = tuple[str, ...]

FACE: Rows = (
    "................",
    ".....nnnnnn.....",
    "....nhhhhhhn....",
    "...nhhhhhhhhn...",
    "..nhhhhhhhhhhn..",
    "..nhnnnnnnnnhn..",
    "..nnggwnnggwnn..",
    "..nngggnngggnn..",
    "..nhnnnnnnnnhn..",
    "..nhsssssssshn..",
    "..nhsssssssshn..",
    "..nhsssnnssshn..",
    "...nhssssssnh...",
    "....nccccccn....",
    "...nccccccccn...",
    "..nccccccccccn..",
)
CROWN: Rows = (
    "...y..y..y..y...",
    "...yy.yy.yy.yy..",
)
TROPHY: Rows = (
    "................",
    "...yyyyyyyyyy...",
    ".y.ywyyyyyyey.y.",
    ".y.ywyyyyyyey.y.",
    ".yyywyyyyyyeyyy.",
    "...ywyyyyyyey...",
    "....yyyyyyyy....",
    ".....yyyyyy.....",
    "......yeey......",
    ".......yy.......",
    ".......ey.......",
    "......yyyy......",
    ".....bbbbbb.....",
    "....bbbbbbbb....",
    "....bnnnnnnb....",
    "....bbbbbbbb....",
)
FLAG: Rows = (
    "nwnwnw..",
    "wnwnwn..",
    "nwnwnw..",
    "wnwnwn..",
    "n.......",
    "n.......",
    "n.......",
    "n.......",
)
GUST: Rows = (
    "........",
    "....w...",
    "....ww..",
    "wwwwwww.",
    "wwwwwww.",
    "....ww..",
    "....w...",
    "........",
)


def face(hood: str, goggles: str, scarf: str) -> Rows:
    swaps = str.maketrans({"h": hood, "g": goggles, "c": scarf})
    return tuple(row.translate(swaps) for row in FACE)


def crowned(rows: Rows) -> Rows:
    return CROWN + rows[len(CROWN) :]


PELL = face("t", "k", "k")
RUSK = face("r", "y", "b")
VELL = face("p", "k", "d")
COBB = face("o", "t", "b")
MARSHAL = crowned(face("d", "y", "y"))
