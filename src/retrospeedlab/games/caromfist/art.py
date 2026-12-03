Rows = tuple[str, ...]

TAMSIN_HEAD: Rows = (
    "......nnnnn.........",
    ".....nkkkkkn........",
    "....nrrrrrrrn.......",
    "....nkppppppn.......",
    "....nkpppnppn.......",
    "....nkppppppn.......",
    ".....nnpppnn........",
    "......nppn..........",
)
TAMSIN_IDLE: Rows = (
    "....nnweeewnn.......",
    "...nwweeeeewwn......",
    "...nwneeeeenwn......",
    "...npneeeeenbbn.....",
    "...nnneeeeenbbbn....",
    ".....nkkkkkknbbn....",
    ".....nsssssn.nn.....",
    ".....nsssssn........",
)
TAMSIN_JAB: Rows = (
    "....nnweeewnn.......",
    "...nwweeeeewwnnn....",
    "...nwneeeeewwwwnbbn.",
    "...npneeeeennnnbbbbn",
    "...nnneeeeen...nbbn.",
    ".....nkkkkkkn.......",
    ".....nsssssn........",
    ".....nsssssn........",
)
TAMSIN_LAUNCH: Rows = (
    "....nnweeewnn..nbbn.",
    "...nwweeeeewwnnbbbbn",
    "...nwneeeeewwwnbbbn.",
    "...npneeeeennnn.nn..",
    "...nnneeeeen........",
    ".....nkkkkkkn.......",
    ".....nsssssn........",
    ".....nsssssn........",
)
TAMSIN_HURT: Rows = (
    ".nn.nnweeewnn.......",
    ".nbnwweeeeewwn......",
    "..nnwneeeeenwn......",
    "....nneeeeenpn......",
    ".....neeeeennn......",
    ".....nkkkkkkn.......",
    ".....nsssssn........",
    ".....nsssssn........",
)
LEGS_STAND: Rows = (
    ".....nssnssn........",
    ".....nssnssn........",
    ".....nssnssn........",
    ".....nssnssn........",
    ".....nssnssn........",
    "....nkkknkkkn.......",
    "....nkkknkkkn.......",
    "....nnnn.nnnn.......",
)
LEGS_STRIDE: Rows = (
    ".....nssnssn........",
    "....nssn.nssn.......",
    "....nssn.nssn.......",
    "...nssn...nssn......",
    "...nssn...nssn......",
    "..nkkkn...nkkkn.....",
    "..nkkkn...nkkkn.....",
    "..nnnnn...nnnnn.....",
)
LEGS_TUCK: Rows = (
    ".....nssnssn........",
    "....nssssssn........",
    "....nsssnsssn.......",
    ".....nkkknkkkn......",
    ".....nkkknkkkn......",
    ".....nnnn.nnnn......",
    "....................",
    "....................",
)
LEGS_KICK: Rows = (
    ".....nssnssn........",
    ".....nssssssnnnnn...",
    ".....nsssssssssskn..",
    ".....nssnnnnnnnnnn..",
    ".....nkkn...........",
    ".....nnnn...........",
    "....................",
    "....................",
)

DECKHAND_HEAD: Rows = (
    "....................",
    ".....nnnnnn.........",
    "....nggggggn........",
    "....nggggggn........",
    "....npppppppn.......",
    "....nppppnppn.......",
    "....npppppssn.......",
    ".....nnppnnn........",
)
DECKHAND_IDLE: Rows = (
    "....nwswswsn........",
    "...nwswswswsn.......",
    "...npswswswpn.......",
    "...nppwswswppn......",
    "...nnnswswsnnn......",
    ".....nkkkkkn........",
    ".....nooooon........",
    ".....nooooon........",
)
DECKHAND_WINDUP: Rows = (
    ".nnnnwswswsn........",
    ".nppnswswswsn.......",
    ".nppnwswswsn........",
    "..nnnswswswpn.......",
    "....nnswswsnn.......",
    ".....nkkkkkn........",
    ".....nooooon........",
    ".....nooooon........",
)
DECKHAND_STRIKE: Rows = (
    "....nwswswsn........",
    "...nwswswswsnnnn....",
    "...npswswswsppppppn.",
    "...nppwswswnnnnnnn..",
    "...nnnswswsn........",
    ".....nkkkkkn........",
    ".....nooooon........",
    ".....nooooon........",
)

HOOKMAN_HEAD: Rows = (
    "....................",
    "......nnnn..........",
    ".....nkkkkn.........",
    "...nnkkkkkknn.......",
    "....npppppppn.......",
    "....nppppnppn.......",
    "....nppppppfn.......",
    ".....nnppnnn........",
)
HOOKMAN_IDLE: Rows = (
    "....nvvvvvvn........",
    "...nvvvwvvvvn.......",
    "...nvnvwvvnvn.......",
    "...npnvvvvntn.......",
    "...nnnvvvvnttn......",
    "....nvvvvvvn.tn.....",
    "....nvvvvvvn........",
    "....nvvnnvvn........",
)
HOOKMAN_WINDUP: Rows = (
    ".ntn.nvvvvvvn.......",
    ".nttnvvvwvvvvn......",
    "..nnnvvvwvvnvn......",
    "....nnvvvvvnpn......",
    ".....nvvvvvnnn......",
    "....nvvvvvvn........",
    "....nvvvvvvn........",
    "....nvvnnvvn........",
)
HOOKMAN_STRIKE: Rows = (
    "....nvvvvvvn........",
    "...nvvvwvvvvnnn.....",
    "...nvnvwvvvvvvvnttn.",
    "...npnvvvvvnnnnn.tn.",
    "...nnnvvvvn.....ntn.",
    "....nvvvvvvn....nn..",
    "....nvvvvvvn........",
    "....nvvnnvvn........",
)

CLACKER_TOP: Rows = (
    "..nn........nn..",
    ".ncn........ncn.",
    ".nccn..nn..nccn.",
    "..nnn.nbbn.nnn..",
)
CLACKER_RAISED: Rows = (
    ".nnn........nnn.",
    "nccn........nccn",
    "ncn..........ncn",
    "nccnnnnbbnnnnccn",
)
CLACKER_SHELL: Rows = (
    "....nnccccnn....",
    "...nccfccfccn...",
    "..nccccccccccn..",
    "..nccfccccfccn..",
    "...nnnnnnnnnn...",
)
CLACKER_LEGS_A: Rows = (
    "..nt.nt..tn.tn..",
    ".nt.nt....tn.tn.",
    ".n..n......n..n.",
)
CLACKER_LEGS_B: Rows = (
    "...nt.nttn.tn...",
    "..nt..nttn..tn..",
    "..n...nnnn...n..",
)

BRUISER_HEAD: Rows = (
    "..........nnnnnn............",
    ".........nppppppn...........",
    "........nppppppppn..........",
    "........npppppnppn..........",
    "........nppppppppn..........",
    "........npkkkkkppn..........",
    ".........nkkkkkkn...........",
)
BRUISER_ARMS_DOWN: Rows = (
    "......nnnnrrrrrrnnnn........",
    ".....nrrrrrrrrrrrrrrn.......",
    "....nrrrrrrbrrrrrrrrrn......",
    "...nprrrrrrrrrrrrrrrrpn.....",
    "...npprrrrrbrrrrrrrrppn.....",
    "..nppnrrrrrrrrrrrrrrnppn....",
    "..nppnrrrrrbrrrrrrrrnppn....",
    "..nppnrrrrrrrrrrrrrrnppn....",
    ".nbbbnrrrrrrrrrrrrrrnbbbn...",
    ".nbbbnkkkkkkkkkkkkkknbbbn...",
    "..nnnnrrrrrrrrrrrrrrnnnn....",
)
BRUISER_RAISED_HEAD: Rows = (
    "..nbbn....nnnnnn......nbbn..",
    "..nbbbn..nppppppn....nbbbn..",
    "...npn..nppppppppn...npn....",
    "...npn..npppppnppn...npn....",
    "...npn..nppppppppn...npn....",
    "...npn..npkkkkkppn...npn....",
    "...nppn..nkkkkkkn..nppn.....",
)
BRUISER_ARMS_UP: Rows = (
    "....npnnnnrrrrrrnnnnpn......",
    ".....nrrrrrrrrrrrrrrn.......",
    "....nrrrrrrbrrrrrrrrrn......",
    "....nrrrrrrrrrrrrrrrrn......",
    "....nrrrrrrbrrrrrrrrrn......",
    ".....nrrrrrrrrrrrrrrn.......",
    ".....nrrrrrbrrrrrrrrn.......",
    ".....nrrrrrrrrrrrrrrn.......",
    ".....nrrrrrrrrrrrrrrn.......",
    ".....nkkkkkkkkkkkkkkn.......",
    "......nnrrrrrrrrrrnn........",
)
BRUISER_LEGS: Rows = (
    "......nrrrrrrrrrrrrn........",
    "......nrrrrrrnrrrrrn........",
    "......nrrrrrn.nrrrrn........",
    "......nssssn...nsssn........",
    "......nssssn...nsssn........",
    "......nssssn...nsssn........",
    "......nssssn...nsssn........",
    ".....nkkkkkn..nkkkkn........",
    ".....nkkkkkn..nkkkkn........",
    ".....nnnnnnn..nnnnnn........",
)

CRABHULK: Rows = (
    "...nnnn......................nnnn...",
    "..nccccn....................nccccn..",
    ".nccnnccn..................nccnnccn.",
    ".ncn..ncn..................ncn..ncn.",
    ".nccnnccn..................nccnnccn.",
    "..nccccn....................nccccn..",
    "...nttn......nn....nn.......nttn....",
    "....ntn.....nbbn..nbbn......ntn.....",
    ".....ntn.....nn....nn......ntn......",
    "......nnnnnnnnnnnnnnnnnnnnnnnn......",
    ".....nccccccccccccccccccccccccn.....",
    "....nccfccccccfccccccfccccccfccn....",
    "....nccccccccccccccccccccccccccn....",
    "....nctttttttttttttttttttttttttn....",
    ".....nccccccccccccccccccccccccn.....",
    "......nnnnnnnnnnnnnnnnnnnnnnnn......",
    "....nt..nt..nt........tn..tn..tn....",
    "...nt..nt..nt..........tn..tn..tn...",
    "..nt..nt..nt............tn..tn..tn..",
    "..n...n...n..............n...n...n..",
)

HEART: Rows = (
    ".nn.nn.",
    "nccnccn",
    "ncccccn",
    ".ncccn.",
    "..ncn..",
    "...n...",
)
FACE: Rows = (
    ".nnnnn.",
    "nrrrrrn",
    "nkppppn",
    "nkppnpn",
    "nkppppn",
    ".nnppn.",
    "...nn..",
)
FISH: Rows = (
    "...nnnnnn.n.",
    "..naaaaaanan",
    ".nanaaaaaaan",
    ".naaaaaaaaan",
    "..naaaaaanan",
    "...nnnnnn.n.",
)

CARGO_WIDTH, CARGO_HEIGHT = 16, 14


def crate_pixel(row: int, column: int) -> str:
    edge = row in (0, CARGO_HEIGHT - 1) or column in (0, CARGO_WIDTH - 1)
    frame = row in (1, CARGO_HEIGHT - 2) or column in (1, CARGO_WIDTH - 2)
    brace = abs((row - 1) * (CARGO_WIDTH - 3) // (CARGO_HEIGHT - 3) - (column - 1)) <= 1
    if edge:
        return "n"
    return "k" if frame or brace else "o"


def ballast_pixel(row: int, column: int) -> str:
    ring = row < 4 and 5 <= column <= 10
    if ring:
        return "n" if row == 0 or column in (5, 10) else ("." if row > 1 and 7 <= column <= 8 else "t")
    inset = max(0, (CARGO_HEIGHT - 1 - row) // 4 - 1)
    if row < 4 or not inset <= column < CARGO_WIDTH - inset:
        return "."
    edge = row in (4, CARGO_HEIGHT - 1) or column in (inset, CARGO_WIDTH - 1 - inset)
    if edge:
        return "n"
    return "f" if row == 5 else ("s" if row > CARGO_HEIGHT - 4 else "t")


CRATE: Rows = tuple("".join(crate_pixel(row, column) for column in range(CARGO_WIDTH)) for row in range(CARGO_HEIGHT))
BALLAST: Rows = tuple(
    "".join(ballast_pixel(row, column) for column in range(CARGO_WIDTH)) for row in range(CARGO_HEIGHT)
)


def frame(*parts: Rows) -> Rows:
    return tuple(row for part in parts for row in part)


def recolored(rows: Rows, swaps: dict[str, str]) -> Rows:
    return tuple("".join(swaps.get(pixel, pixel) for pixel in row) for row in rows)


CREW_LEGS_STAND = recolored(LEGS_STAND, {"s": "o"})
CREW_LEGS_STRIDE = recolored(LEGS_STRIDE, {"s": "o"})
