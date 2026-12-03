from retrospeedlab.games.drumfort.pixels import nudged, replaced, swapped

WINDER = (
    "......kkkk......",
    ".....kyyyyk.....",
    "....kyk..kyk....",
    "....kyk..kyk....",
    ".....kyyyyk.....",
    "......kkkk......",
    ".......kk.......",
    "....kkkkkkkk....",
    "...kbbbbbbbbk...",
    "..kbywbbbbbbnk..",
    "..kbwbbkkkbbnk..",
    "..kbbbkcwckbnk..",
    "..kbbbkcckkbnk..",
    "..kbbbbkkkbbnk..",
    "..knbbbbbbbnnk..",
    "...knnnnnnnnk...",
    "....kgk..kgk....",
    "....kkk..kkk....",
)
WINDER_TURNED = replaced(
    WINDER,
    0,
    (
        ".......kk.......",
        "......kyyk......",
        "......kywk......",
        "......kyyk......",
        "......kyyk......",
        ".......kk.......",
    ),
)
WINDER_FRAMES = (WINDER, WINDER_TURNED)

CORKER = (
    "................",
    "....kkkkkkkkkk..",
    "...kyyybbbbbbbkk",
    "...kybbbbbbbbbwk",
    "...kbbbbbbbbbbwk",
    "...knnnnnnnnnnkk",
    "....kkrrrrkkkk..",
    "...krrorrrrk....",
    "..krrrwkrrrrk...",
    "..krrrkkrrrrk...",
    "..kmrrrrrrrmk...",
    "...kmmmmmmmk....",
    "..kkkk...kkkk...",
    ".kgssgk.kgssgk..",
    ".ksggsk.ksggsk..",
    "..kkkk...kkkk...",
)
CORKER_FRAMES = (CORKER, nudged(CORKER, 1, 5, 1))

BULWARK = (
    "...kkkkkkkkkk...",
    "..knnnnnnnnnnk..",
    ".knoooooooooonk.",
    ".kbyyyyyyyyyybk.",
    ".kbbbbbbbbbbbbk.",
    ".knowoooooooonk.",
    ".knwoooooooonnk.",
    ".knoookooookonk.",
    ".knoookooookonk.",
    ".knoooooooooonk.",
    ".knoookkkkooonk.",
    ".knoooooooooonk.",
    ".kbyyyyyyyyyybk.",
    ".kbbbbbbbbbbbbk.",
    ".knoooooooooonk.",
    ".knoooooooooonk.",
    ".knnnnnnnnnnnnk.",
    "..kkkkkkkkkkkk..",
)
BULWARK_DENTED = replaced(
    BULWARK,
    5,
    (
        ".knowooookooonk.",
        ".knwoooookoonnk.",
        ".knoookookookonk",
        ".knoookoook.konk",
        ".knoooookoooonk.",
    ),
)
BULWARK_BROKEN = replaced(
    replaced(
        BULWARK_DENTED,
        0,
        (
            "...kkkkkk.......",
            "..knnnnnnkk.....",
            ".knoooooook.....",
            ".kbyyyyyyybkk...",
            ".kbbbbbbkbbbbk..",
        ),
    ),
    13,
    (
        ".kbbbbkbbbbbbk..",
        ".knooookoooonk..",
        ".knookooooooonk.",
    ),
)
BULWARK_FRAMES = (BULWARK, BULWARK_DENTED, BULWARK_BROKEN)

SPARKER = (
    "......kkkk......",
    ".....kcwwck.....",
    "....kcwccwck....",
    "....kcccccck....",
    ".....kcccck.....",
    "......kssk......",
    ".....ksggsk.....",
    ".....kgssgk.....",
    ".....ksggsk.....",
    ".....kgssgk.....",
    ".....ksggsk.....",
    "....kkbbbbkk....",
    "...kbyyyyyybk...",
    "...kbbbbbbbbk...",
    "..knbbbkkbbbnk..",
    "..knbbkuukbbnk..",
    "..knnbbkkbbnnk..",
    "...kkkkkkkkkk...",
)
SPARKER_LIT = replaced(
    SPARKER,
    0,
    (
        "..y...kkkk...y..",
        "...y.kwwwwk.y...",
        "....kwwccwwk....",
        "..y.kwcwwcwk.y..",
        ".....kwwwwk.....",
    ),
)
SPARKER_FRAMES = (SPARKER, SPARKER_LIT)

FUSE = (
    "...........y....",
    "..........yoy...",
    "...........r....",
    "..........k.....",
    ".........k......",
    "......kkkk......",
    "....kkggggkk....",
    "...kgsswggggk...",
    "..kgswsggggggk..",
    "..kgssgggggggk..",
    "..krrrrrrrrrrk..",
    "..kroyrrrrrrrk..",
    "..kggggggggggk..",
    "...kgggggggggk..",
    "....kkggggkk....",
    "......kkkk......",
)
FUSE_FRAMES = (FUSE, swapped(FUSE, {"y": "w", "o": "y"}))
