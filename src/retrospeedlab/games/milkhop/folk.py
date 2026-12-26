from retrospeedlab.games.milkhop.art import MILA, MILA_HOP, Rows

CAPPED_HEAD: Rows = (
    "......nnnn......",
    "....nnccccnn....",
    "...nccccyyccn...",
    "..ncccccccccnnn.",
)
MILA_CAPPED: Rows = (*CAPPED_HEAD, *MILA[4:])
MILA_CAPPED_HOP: Rows = (*CAPPED_HEAD, *MILA_HOP[4:])

DAD_CAP: Rows = (
    "...nnnnn............",
    "..nccccyn...........",
    ".nccccccccnn........",
    ".nnnnnnnnnnnn.......",
)
DAD_BARE: Rows = (
    "....................",
    "...n.n.n............",
    "..nkknkkn...........",
    ".nkkkkkkkn..........",
)
DAD_FACE: Rows = (
    ".nkssssssn..........",
    ".nkssnsssn..........",
    ".nkssssssssn........",
    "..nsddddssn.........",
    "..nssssssn..........",
)
DAD_GRIN: Rows = (DAD_FACE[0], ".nksnsnssn..........", *DAD_FACE[2:4], "..nsWWWWsn..........")
DAD_BODY: Rows = (
    "...nnssnn...........",
    "..nWWWWWWn..........",
    ".nWWWcWWWWn.........",
    ".nWWWcWWWsWn........",
    ".nWWWcWWWWWn........",
    ".nWWWWWWWWWnnnnnnnn.",
    ".nccccccccWWWWWWWWWn",
    ".nccccccccWkWWWkWWWn",
    ".nnccccnnnWWWWWWWWWn",
    "..nccccn..nnnnnnnnsn",
    "..nccccn.........nn.",
    "..nddddn............",
    "..nnnnnn............",
)
DAD: Rows = (*DAD_CAP, *DAD_FACE, *DAD_BODY)
DAD_GRINNING: Rows = (*DAD_CAP, *DAD_GRIN, *DAD_BODY)
DAD_GIVEN: Rows = (*DAD_BARE, *DAD_GRIN, *DAD_BODY)

CAP: Rows = (
    "..nnnnn...",
    ".nccccyn..",
    "nccccccccn",
    "nnnnnnnnnn",
)
CRATE_TOP = ".nnn.nnn.nnn.nnn."
CRATE_BOX: Rows = (
    "nnnnnnnnnnnnnnnnn",
    "npppppppppppppppn",
    "npdpdpdpdpdpdpdpn",
    "npppnnnnnnnnnpppn",
    "npppppppppppppppn",
    "nnnnnnnnnnnnnnnnn",
)
CRATE: Rows = (
    CRATE_TOP,
    ".nrn.nrn.nrn.nrn.",
    "nnWnnnWnnnWnnnWnn",
    "nWWWnWWWnWWWnWWWn",
    *CRATE_BOX,
)
EMPTY_CRATE: Rows = (*(row.replace("W", "w").replace("r", "w") for row in CRATE[:4]), *CRATE_BOX)
FINGER: Rows = (
    "nnnnnn..",
    "nssssnnn",
    "nssssssn",
    "nnnnnnnn",
)
STORY_ARTS: tuple[tuple[str, Rows], ...] = (
    ("Mila capped", MILA_CAPPED),
    ("Mila capped hop", MILA_CAPPED_HOP),
    ("Dad", DAD),
    ("Dad grin", DAD_GRINNING),
    ("Dad given", DAD_GIVEN),
    ("Cap", CAP),
    ("Crate", CRATE),
    ("Empty crate", EMPTY_CRATE),
    ("Finger", FINGER),
)
