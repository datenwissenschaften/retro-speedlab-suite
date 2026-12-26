from retrospeedlab.games.sumspire.blob import Rows

EDGE = "k"
CLEAR = "."
SIDE_BODY = (
    ".......nn.....",
    "......nppn....",
    ".......nnnn...",
    "....nnnnnnkn..",
    "...nnnnnnnnnnr",
    "..nnnnnnnnnmm.",
    ".nnnnnnnnnmmm.",
    "pnnnnnnnnmmmm.",
    "p.nnnnnnnmmm..",
)
SIDE_FEET = (".pp.nn..nn....", ".pp..nn.nn....")
SAD_HEAD = (
    "............",
    "....nppn....",
    ".....nnnn...",
    "....nnnnnn..",
    "....nnnkknr.",
)
UPRIGHT_HEAD = (
    "....nppn....",
    "....nppn....",
    ".....nnnn...",
    "....nnnknn..",
    "....nnnnnnr.",
)
RAISED_HEAD = (
    "....nppn..n.",
    "....nppn..n.",
    ".....nnnn.n.",
    "....nnnknnn.",
    "....nnnnnnr.",
)
UPRIGHT_BODY = (
    ".....nnnn...",
    "....nnmmn...",
    "...nnmmmmn..",
    "...nnmmmmn..",
    "...nnmmmmn..",
    "p..nnmmmn...",
    ".p.nnnnnn...",
    "..ppnn.nn...",
)
THIMBLE = (
    "..kkkk..",
    ".kmwmmk.",
    ".kmsmsk.",
    ".ksmsmk.",
    "kmmsmsmk",
    "kwmmmmsk",
    "kkkkkkkk",
    "........",
)
SEED = (
    "........",
    "....nnn.",
    "...nwyn.",
    "..nwyon.",
    ".nwyoon.",
    ".nyoon..",
    "..nnn...",
    "........",
)
RAISIN = (
    "........",
    "..kkkk..",
    ".kpppdk.",
    "kpdpppdk",
    "kppdpppk",
    ".kdppdk.",
    "..kkkk..",
    "........",
)
SACK = (
    "......kkkk......",
    ".....kyyyyk.....",
    "......kyyk......",
    ".....knnnnk.....",
    "....knnnnnnk....",
    "...knnnnnnnnk...",
    "..knnonnnnnnnk..",
    "..knnnnnnnonnk..",
    ".knnnnnnnnnnnnk.",
    ".knnnonnnnnnnnk.",
    ".knnnnnnnnnonnk.",
    ".knnnnnnnnnnnnk.",
    ".knnnnnonnnnnnk.",
    "..knnnnnnnnnnk..",
    "...kkkkkkkkkk...",
    "................",
)


def outlined(rows: Rows) -> Rows:
    width = len(rows[0]) + 2
    padded = [CLEAR * width, *(CLEAR + row + CLEAR for row in rows), CLEAR * width]

    def filled(x: int, y: int) -> bool:
        return 0 <= y < len(padded) and 0 <= x < width and padded[y][x] != CLEAR

    def pixel(x: int, y: int) -> str:
        if padded[y][x] != CLEAR:
            return padded[y][x]
        near = any(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        return EDGE if near else CLEAR

    return tuple("".join(pixel(x, y) for x in range(width)) for y in range(len(padded)))


MOUSE_SIDE = tuple(outlined((*SIDE_BODY, feet)) for feet in SIDE_FEET)
MOUSE_UP = tuple(outlined((*head, *UPRIGHT_BODY)) for head in (UPRIGHT_HEAD, RAISED_HEAD, SAD_HEAD))
