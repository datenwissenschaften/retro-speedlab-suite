from retrospeedlab.games.caromfist.art import Rows

MA_HEAD: Rows = (
    "......nnnnn.........",
    ".....nfffffn........",
    "....nfffffffn.......",
    "....nfppppppn.......",
    "....nfpnppnpn.......",
    "....nfppppppn.......",
    ".....nnpccpn........",
    "......nppn..........",
)
MA_LEGS: Rows = (
    "....nccccccccn......",
    "....nccccccccn......",
    ".....nnpnnpnn.......",
    "......npnnpn........",
    "......npnnpn........",
    ".....nkknnkkn.......",
    ".....nkknnkkn.......",
    ".....nnnnnnnn.......",
)
MA_FRY: Rows = (
    *MA_HEAD,
    "....nnccccccnn......",
    "...ncccwwwwcccn.....",
    "...ncncwwwwcncn.....",
    "...ncncwwwwcncn.....",
    "...npnwwwwwwnpn.....",
    "....nnwwwwwwnn......",
    "....nccwwwwccn......",
    "....nccccccccn......",
    *MA_LEGS,
)
MA_PLAYS: Rows = (
    *MA_HEAD,
    "....nnccccccnn......",
    "...ncccwwwwcccn.....",
    "..npccnwwwwnccpn....",
    "..npnnwwwwwwnnpn....",
    "...nn.wwwwww.nn.....",
    "....nnwwwwwwnn......",
    "....nccwwwwccn......",
    "....nccccccccn......",
    *MA_LEGS,
)
