from retrospeedlab.games.duskstep.art import FOX_JUMP, FOX_RUN, FOX_STRIDE, Rows

LEGS = 13


def dressed(rows: Rows, foot: str) -> Rows:
    legs = tuple(row.replace("o", "w").replace("r", foot) for row in rows[LEGS:])
    return (*rows[:LEGS], *legs)


SOCK_RUN, SOCK_STRIDE, SOCK_JUMP = (dressed(rows, "x") for rows in (FOX_RUN, FOX_STRIDE, FOX_JUMP))
SHOE_RUN, SHOE_STRIDE = (dressed(rows, "t") for rows in (FOX_RUN, FOX_STRIDE))
VESPER_SIT: Rows = (
    "..........o..o..",
    "..........ooooo.",
    "..........onooow",
    ".........ooooown",
    "..........owwo..",
    ".........oowwo..",
    "........ooowwo..",
    "........ooowwo..",
    ".......poooowo..",
    ".......ppooowo..",
    "..rr...ppooooo..",
    ".rooo..ooooooo..",
    "roowo.oooooowo..",
    "rowwwoooooowwo..",
    ".wwwwwwwoooxwx..",
    "..wwwwwwwwxx.xx.",
)
VESPER_SIGH: Rows = (
    "................",
    "..........o..o..",
    "..........ooooo.",
    "..........onnoow",
    ".........ooooown",
    "..........owwo..",
    ".........oowwo..",
    "........ooowwo..",
    ".......poooowo..",
    ".......ppooowo..",
    "..rr...ppooooo..",
    ".rooo..ooooooo..",
    "roowo.oooooowo..",
    "rowwwoooooowwo..",
    ".wwwwwwwoooxwx..",
    "..wwwwwwwwxx.xx.",
)
MAGPIE_PERCH: Rows = (
    "................",
    "...........nnn..",
    "..........nnnnn.",
    "..........nmnnng",
    "..........nnnnn.",
    ".........twwnn..",
    "........ttwwwn..",
    ".......tttwwwn..",
    "......nttwwwnn..",
    ".....nnnnwwnn...",
    "....nnnnnnnn....",
    "...nnn..g.g.....",
    "..nnn...g.g.....",
    ".nn....gg.gg....",
)
MAGPIE_SING: Rows = (
    "................",
    "...........nnn..",
    "..........nnnnng",
    "..........nmnn..",
    "..........nnnnng",
    ".........twwnn..",
    "........ttwwwn..",
    ".......tttwwwn..",
    "......nttwwwnn..",
    ".....nnnnwwnn...",
    "....nnnnnnnn....",
    "...nnn..g.g.....",
    "..nnn...g.g.....",
    ".nn....gg.gg....",
)
