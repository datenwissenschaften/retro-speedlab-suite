from retrospeedlab.games.zenith_rush.pixels import Rows, swapped

PARRY_HEAD = (
    "................",
    "......kkkkk.....",
    ".....kooooook...",
    "....kooooooook..",
    "....kcckcckkk...",
    "....kpppppk.....",
    "....kppkppk.....",
    ".....kpppk......",
)
PARRY_IDLE = (
    *PARRY_HEAD,
    "...kkwwwwk......",
    "..kwkbbbbbk.....",
    ".kw.kbbbbbk.....",
    "....kpbbbpk.....",
    "....kbbbbbk.....",
    "....kbbkbbk.....",
    "....kggkggk.....",
    ".....kk.kk......",
)
PARRY_POLISH = (
    *PARRY_HEAD,
    "...kkwwwwk......",
    "..kwkbbbbbkkkk..",
    ".kw.kbbbbbbbpwk.",
    "....kbbbbbk.kk..",
    "....kbbbbbk.....",
    "....kbbkbbk.....",
    "....kggkggk.....",
    ".....kk.kk......",
)
PARRY_SALUTE = (
    "................",
    "......kkkkk.....",
    ".....kooooook...",
    "....koooooookkk.",
    "....kcckcckkpk..",
    "....kpppppkbk...",
    "....kppkppkbk...",
    ".....kpppkbk....",
    "...kkwwwwkbk....",
    "..kwkbbbbbk.....",
    ".kw.kbbbbbk.....",
    "....kpbbbbk.....",
    "....kbbbbbk.....",
    "....kbbkbbk.....",
    "....kggkggk.....",
    ".....kk.kk......",
)
ADA_HEAD = (
    "................",
    "....kkkk........",
    "...kwwwwk.......",
    "..kwwswwwk......",
)
ADA_FACE = (
    "..kwppppwk......",
    "..kwkpkppk......",
    "...kppppk.......",
)
ADA_LOOKING = (
    "..kwpkpkwk......",
    "..kwppppk.......",
    "...kppppk.......",
)
ADA_SEATED = (
    "...krrrrk.......",
    "..krrrrrrk......",
    "..krrrrrppk.....",
    "..krrrrrrrrrk...",
    "..kmmmmmmmmmk...",
    "...kk....kmk....",
    ".........kmk....",
    ".........kggk...",
)
ADA_GIVING = (
    "...krrrrk.......",
    "..krrrrrrkkkk...",
    "..krrrrrrrrpk...",
    "..krrrrrrrrrk...",
    "..kmmmmmmmmmk...",
    "...kk....kmk....",
    ".........kmk....",
    ".........kggk...",
)
ADA_STANDING = (
    "...krrrrrk......",
    "..krrrrrrrk.....",
    "..krprrrprk.....",
    "...kmmmmmk......",
    "...kmmmmmk......",
    "...kmmmmmk......",
    "....kmkmk.......",
    "....kgkgk.......",
)
ADA_SALUTE = (
    "................",
    "....kkkk........",
    "...kwwwwkkk.....",
    "..kwwswwkpk.....",
    "..kwpkpkkrk.....",
    "..kwppppkrk.....",
    "...kppppkrk.....",
    "...krrrrrk......",
    "..krrrrrrk......",
    "..krprrrrk......",
    "...kmmmmmk......",
    "...kmmmmmk......",
    "...kmmmmmk......",
    "....kmkmk.......",
    "....kgkgk.......",
    "................",
)
ADA_FRAMES: tuple[Rows, ...] = (
    (*ADA_HEAD, *ADA_FACE, *ADA_SEATED, "................"),
    (*ADA_HEAD, *ADA_LOOKING, *ADA_SEATED, "................"),
    (*ADA_HEAD, *ADA_FACE, *ADA_GIVING, "................"),
    (*ADA_HEAD, *ADA_LOOKING, *ADA_STANDING, "................"),
    ADA_SALUTE,
)
YOUNG_ADA = swapped(ADA_FRAMES[1], {"w": "o", "s": "y"})
PARRY_FRAMES: tuple[Rows, ...] = (PARRY_IDLE, PARRY_POLISH, PARRY_SALUTE)
WHISTLE = (
    "........",
    "........",
    "......kk",
    "....kksw",
    "..kkswsk",
    "kkswsgk.",
    "kwsgkk..",
    ".kkk....",
)
NOTE_FRAMES: tuple[Rows, ...] = (
    (
        "...kk...",
        "...kyk..",
        "...kykk.",
        "...k.yk.",
        ".kkk.k..",
        "kyyyk...",
        "kyyyk...",
        ".kkk....",
    ),
    (
        ".kkkkkk.",
        ".kyyyyk.",
        ".kk..kk.",
        ".k...k..",
        "kk..kk..",
        "yyk.yyk.",
        "yyk.yyk.",
        "kk..kk..",
    ),
)
RADIO = (
    "............ks..",
    "...........ks...",
    "..........ks....",
    ".........ks.....",
    "..kkkkkkkkkkkk..",
    ".kooooooooooook.",
    ".kokkkkkkogggok.",
    ".kokgkgkkoggrok.",
    ".kokkkkkkogggok.",
    ".kokgkgkkoooook.",
    ".kokkkkkkoyoyok.",
    ".kooooooooooook.",
    "..kkkkkkkkkkkk..",
    "..kk........kk..",
)
RADIO_FRAMES: tuple[Rows, ...] = (RADIO, swapped(RADIO, {"r": "y", "g": "e"}))
