from retrospeedlab.games.floeporter.art import ILKA_FRONT, ILKA_SIDE, Rows

ILKA_WALK: Rows = (
    *ILKA_SIDE[:13],
    "...nkkkn..nkkn..",
    "..nkkkn....nkkn.",
    "...nnn......nnn.",
)
ILKA_CHEER: Rows = (
    "nn............nn",
    "nWn.nnnnnnnn.nWn",
    "nrnnrrrrrrrrnnrn",
    "nrnrWWWWWWWWrnrn",
    "nrnrWppppppWrnrn",
    "nrnrWpnppnpWrnrn",
    "nrnrWppnnppWrnrn",
    ".nrrrWWWWWWrrrn.",
    "..nrrrrrrrrrrn..",
    "..nrrrrrrrrrrn..",
    "..nrryyyyyyrrn..",
    *ILKA_FRONT[11:],
)
ILKA_PROMISE: Rows = (
    *ILKA_FRONT[:8],
    ".nrrrrrWWrrrrrn.",
    ".nWrrrrWWrrrrrn.",
    *ILKA_FRONT[10:],
)
SAMI_HAT: Rows = (
    "................",
    ".......yy.......",
    ".....nnyynn.....",
    "....neeeeeen....",
    "...neeeeeeeen...",
    "...nWWWWWWWWn...",
    "...nppppppppn...",
)
SAMI_BODY: Rows = (
    "...nvvvvvvvvn...",
    "..nvvvvvvvvvvn..",
    "..npvvvvvvvvpn..",
    "...nkkkkkkkkn...",
    "...nbbn..nbbn...",
    "....nn....nn....",
)
SAMI: Rows = (*SAMI_HAT, "...nppnppnppn...", "...nppppppppn...", "....npprrppn....", *SAMI_BODY)
SAMI_SAD: Rows = (*SAMI_HAT, "...nppppppppn...", "...nppnppnppn...", "....nppppppn....", *SAMI_BODY)
SAMI_GLAD: Rows = (*SAMI_HAT, "...npnnppnnpn...", "...nppppppppn...", "....nprrrrpn....", *SAMI_BODY)
SAMI_BACK: Rows = (
    *SAMI_HAT[:5],
    "...nWWWWWWWWn...",
    "...nbbbbbbbbn...",
    "...nbbbbbbbbn...",
    "...nbbbbbbbbn...",
    "....nbbbbbbn....",
    *SAMI_BODY,
)
JAR_TOP: Rows = (
    "................",
    "....nnnnnnnn....",
    "....nggggggn....",
    "....nnnnnnnn....",
    "...nWfffffffn...",
)
JAR: Rows = (
    *JAR_TOP,
    "..nWfffffffffn..",
    "..nWfffffffffn..",
    "..nWfffffffffn..",
    "..nWffyffffffn..",
    "..nWfyyyfyfffn..",
    "..nWyyyyyyyyfn..",
    "..nfyyyyyyyyyn..",
    "..nyyyyyyyyyyn..",
    "..nfyyyyyyyyfn..",
    "...nnnnnnnnnn...",
    "................",
)
JAR_SHAKE: Rows = (
    *JAR_TOP,
    "..nWffffyffffn..",
    "..nWfyffffyffn..",
    "..nWffffffyffn..",
    "..nWyfffyffffn..",
    "..nWffyffffyfn..",
    "..nWfffyyyyffn..",
    "..nfyyyyyyyyyn..",
    "..nyyyyyyyyyyn..",
    "..nfyyyyyyyyfn..",
    "...nnnnnnnnnn...",
    "................",
)
FIDDLE: Rows = (
    "......nn........",
    "......nbn.......",
    "......nnn.......",
    "......nyn.......",
    "......nyn.......",
    "......nyn.......",
    ".....nbybn......",
    "....nbbybbn.....",
    "....npbybbn.....",
    ".....nbybn......",
    "....nbbybbn.....",
    "...nbpbybbbn....",
    "...nbbbybbbn....",
    "....nbbbbbn.....",
    ".....nnnnn......",
    "................",
)
NOTE: Rows = ("...nn...", "...nyn..", "...nyyn.", "...ny.n.", ".nnny...", "nyyyn...", "nyyn....", ".nn.....")
NOTES: Rows = ("..nnnnn.", "..nyyyyn", "..ny..yn", "..ny..yn", "nnny.nyn", "nyyynyyn", "nyynyyn.", ".nn..n..")
HEART: Rows = ("........", ".nn.nn..", "nrrnrrn.", "nrrrrrn.", ".nrrrn..", "..nrn...", "...n....", "........")
