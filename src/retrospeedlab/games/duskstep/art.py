Rows = tuple[str, ...]

FOX_BODY: Rows = (
    "................",
    "................",
    "................",
    "...........o..o.",
    "..........ooooo.",
    "..........onooow",
    ".........ooooown",
    "..rr.....ooowww.",
    ".rooo..pooooo...",
    "roowo.ppoooooo..",
    "rowww.ppoowwoo..",
    ".www...pooowwo..",
)
FOX_RUN: Rows = (
    *FOX_BODY,
    "........oooooo..",
    "........o....o..",
    ".......o......o.",
    "......r........r",
)
FOX_STRIDE: Rows = (
    *FOX_BODY,
    "........oooooo..",
    "........o...o...",
    ".........o.o....",
    ".........rr.....",
)
FOX_JUMP: Rows = (
    *FOX_BODY,
    "........oooooo..",
    ".......oor..roo.",
    "................",
    "................",
)
FOX_FALL: Rows = (
    *FOX_BODY,
    "........oooooo..",
    "........o....o..",
    "........o....o..",
    "........r....r..",
)

MAGPIE_UP: Rows = (
    "......nn........",
    ".......nn.......",
    "........nn......",
    "........nnn.....",
    "nn.......nnn.nn.",
    ".nnnn...wwnnnnmg",
    "...nnnnnwwwnnnpp",
    "......nnnnnnn.pp",
    ".......nn.......",
    "................",
    "................",
)
MAGPIE_DOWN: Rows = (
    "................",
    "................",
    "................",
    "................",
    "nn...........nn.",
    ".nnnn...wwnnnnmg",
    "...nnnnnwwwnnnpp",
    "......nnnnnnn.pp",
    "........nnn.....",
    ".......nn.......",
    "......nn........",
)

BRICKS: Rows = (
    "bbbbbbbrbbbbbbbr",
    "bbbbbbbrbbbbbbbr",
    "bbbbbbbrbbbbbbbr",
    "rrrrrrrrrrrrrrrr",
    "bbbrbbbbbbbrbbbb",
    "bbbrbbbbbbbrbbbb",
    "bbbrbbbbbbbrbbbb",
    "rrrrrrrrrrrrrrrr",
)
BLOCK: Rows = (*BRICKS, *BRICKS)
ROOFTOP: Rows = (
    "gggggggggggggggg",
    "cccccccccccccccc",
    "cwccccccccwccccc",
    "gggggggggggggggg",
    *BRICKS[:4],
    *BRICKS,
)
WINDOW: Rows = (
    *BRICKS[:4],
    "bbbgggggggggbbbb",
    "bbbgsssgsssgbbbb",
    "bbbgsssgsssgbbbb",
    "rrrgggggggggrrrr",
    "bbbgsssgsssgbbbb",
    "bbbgsssgsssgbbbb",
    "bbbgggggggggbbbb",
    "rrrrrrrrrrrrrrrr",
    *BRICKS[:4],
)
AWNING: Rows = (
    *BRICKS,
    "pppppppppppppppp",
    "xxwwxxwwxxwwxxww",
    "xxwwxxwwxxwwxxww",
    "xxwwxxwwxxwwxxww",
    "xxwwxxwwxxwwxxww",
    ".x.w.x.w.x.w.x.w",
    "................",
    "................",
)
RAIL: Rows = (
    "gggggggggggggggg",
    "yyyyyyyyyyyyyyyy",
    "gggggggggggggggg",
    "pgppgppgppgppgpp",
    *BRICKS[:4],
    *BRICKS,
)
SPIKES: Rows = (
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "..x...x...x...x.",
    "..x...x...x...x.",
    ".ggg.ggg.ggg.ggg",
    ".ggg.ggg.ggg.ggg",
    "gggggggggggggggg",
    "..g...g...g...g.",
    "..g...g...g...g.",
    "..g...g...g...g.",
    "..g...g...g...g.",
    "gggggggggggggggg",
)
PLANK: Rows = (
    "pppppppppppppppp",
    "pwpppppwpppppwpp",
    "rrrrrrrrrrrrrrrr",
    ".r............r.",
    "..r..........r..",
    "...r........r...",
)

HEART: Rows = (
    ".xx.xx.",
    "xxxxxxx",
    "xxxxxxx",
    ".xxxxx.",
    "..xxx..",
    "...x...",
)
PARCEL: Rows = (
    "pppppppp",
    "ppppyppp",
    "yyyyyyyy",
    "ppppyppp",
    "ppppyppp",
    "pppppppp",
)
