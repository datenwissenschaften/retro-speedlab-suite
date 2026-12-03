from retrospeedlab.games.drumfort.pixels import Rows, framed, replaced, swapped

NIBBLER = (
    "................",
    "......kkkkk.....",
    ".....krrrrrkk...",
    "....krroorrrrk..",
    "..kkrwkrrrrrrrk.",
    ".kssrkkrrrmrrrk.",
    "ks.kkrrrrrmrrmk.",
    ".kssrrrrrmrrmmk.",
    "..kkmrrrrmmmmk..",
    "...kmmmmmmmmk...",
    "...kg..kg..kg...",
    "..kg..kg..kg....",
)
NIBBLER_STEP = replaced(
    NIBBLER,
    10,
    (
        "....kg..kg..kg..",
        "....kg..kg..kg..",
    ),
)
NIBBLER_FRAMES = (NIBBLER, NIBBLER_STEP)

SCUTTLER = framed(
    17,
    (
        "................",
        "........k.k.k...",
        ".....kkkokokokk.",
        "...kkoooooooooook",
        "..kowkooyoooooook",
        ".ksokkoooooooook.",
        "ks.koooooooorrk..",
        ".kskrrrrrrrrrk...",
        "..kgkgkgkgkgk....",
        ".kg.kg.kg.kg.....",
    ),
)
SCUTTLER_STEP = replaced(
    SCUTTLER,
    8,
    framed(
        17,
        (
            "...kgkgkgkgkgk..",
            "....gk.gk.gk.gk.",
        ),
    ),
)
SCUTTLER_FRAMES = (SCUTTLER, SCUTTLER_STEP)

HELMBUG = swapped(NIBBLER, {"r": "m", "o": "r", "m": "p"})
HELMBUG_FRAMES = (HELMBUG, swapped(NIBBLER_STEP, {"r": "m", "o": "r", "m": "p"}))
HELM = (
    "....kkkkkk....",
    "..kkssswssk...",
    ".ksswsssssgk..",
    "kssssgssssgk..",
    "kgsgsgsgsgsgk.",
    ".kkkkkkkkkkkk.",
)

SKIPPER = (
    "....kkkkkk......",
    "...keeeeeek.....",
    "..keewkeeeek....",
    ".kseekkeeedek...",
    "ks.keeeeeddek...",
    ".kskeeeedddk....",
    "...kkdddddk.....",
    ".....kkkkk......",
    "......ksk.......",
    ".....ks.sk......",
    "......ksk.......",
    ".....ks.sk......",
    "......ksk.......",
    ".....kgggk......",
    "....kgkkkgk.....",
    "....kk...kk.....",
)
SKIPPER_SQUASH = (
    "................",
    "................",
    "....kkkkkk......",
    "...keeeeeek.....",
    "..keewkeeeek....",
    ".kseekkeeedek...",
    "ks.keeeeeddek...",
    ".kskeeeedddk....",
    "...kkdddddk.....",
    ".....kkkkk......",
    "......ksk.......",
    ".....kssssk.....",
    "......ksk.......",
    ".....kgggk......",
    "....kgkkkgk.....",
    "....kk...kk.....",
)
SKIPPER_FRAMES = (SKIPPER, SKIPPER_SQUASH)

BRUTE = (
    "........kkkkkkk.......",
    "......kkmmmmmmmkk.....",
    ".....kmmrrrrrrrmmk....",
    "....kmrrroorrrrrrmk...",
    "...kmrrooorrrrrrrrmk..",
    "..kmrrwwkrrrrrrrrrmk..",
    ".kwkrrwkkrrrrrrrrrrmk.",
    "kww.krrrrrrrrmrrrrrmk.",
    "kw..kkrrrrrrrmrrrrrmk.",
    ".k.ksskkrrrrmrrrrrmmk.",
    "..ksssskrrrrmrrrrmmmk.",
    "...kkkkrrrrmmrrrmmmk..",
    "....kmmmmmmmmmmmmmk...",
    ".....kmmmmmmmmmmmk....",
    "......kkkkkkkkkkk.....",
    "......kgk..kgk..kgk...",
    ".....kgk..kgk..kgk....",
    ".....kk...kk...kk.....",
)
BRUTE_STEP = replaced(
    BRUTE,
    15,
    (
        ".......kgk..kgk..kgk..",
        ".......kgk..kgk..kgk..",
        ".......kk...kk...kk...",
    ),
)
BRUTE_FRAMES = (BRUTE, BRUTE_STEP)


FERROX_WIDTH = 48
FERROX_SHELL = (
    "..............................kkkk",
    ".............................kgsgk",
    ".............................kgggk",
    ".............................krrrk",
    ".............................kgggk",
    "...................kkkkkkkkkkkgggkkkk",
    ".................kkmmmmmmmmmmmmmmmmmmkk",
    "...............kkmrrrrrrrrrrrrrrrrrrrrmkk",
    ".............kkmrrrooorrrrrrrrrrrrrrrrrrmk",
    "............kmrrroooorrrryrrrrrrrryrrrrrrmk",
    "...........kmrrooorrrrrrrrrrrrrrrrrrrrrrrrmk",
    "..........kmrroorrrrrrmrrrrrrrrrmrrrrrrrrrrmk",
    ".........kmrrorrrrrrrmrrrrrrrrrrmrrrrrrrrrrmk",
    "........kmrrrrrrrrrrmrrrrrrrrrrrmrrrrrrrrrrrmk",
    ".......kmrrrrrrrrrrmrrrrrrrrrrrrmrrrrrrrrrrrmk",
    "......kkkkkkkkrrrrmrrrrrrrrrrrrrmrrrrrrrrrrrmk",
    ".....kgggggggkkrrmrrrrrrrrrrrrrrmrrrrrrrrrrrmk",
)
FERROX_EYES = (
    "....kgsywkgywkgkrmrrrrrrrrrrrrrrmrrrrrrrrrrmmk",
    "....kgyywkyywkgkmrrrrrrrrrrrrrrrrmrrrrrrrrrmmk",
)
FERROX_GLARE = (
    "....kgswykgwykgkrmrrrrrrrrrrrrrrmrrrrrrrrrrmmk",
    "....kgwwykwwykgkmrrrrrrrrrrrrrrrrmrrrrrrrrrmmk",
)
FERROX_JAW = (
    "....kgkkkgkkkggkmrrrrrrrrrrrrrrrrmrrrrrrrrmmmk",
    "....kgggggggggkmmrrrrrrrrrrrrrrrrmrrrrrrrmmmk",
    "...kgkwkwkwkwkgkmrrrrrrrrrrrrrrrrrmrrrrmmmmk",
    "...kgoooooooookmmmrrrrrrrrrrrrrrrrrmmmmmmmk",
    "...kgoyyyyyyookmmmmrrrrrrrrrrrrrmmmmmmmmmk",
    "...kgooooooookkmmmmmmmmmmmmmmmmmmmmmmmmmk",
    "..kssk.kwkwkwkgkkmmmmmmmmmmmmmmmmmmmmmkk",
    ".kssssk.kkkkkkkk.kkkkkkkkkkkkkkkkkkkkk",
)
FERROX_LEGS = (
    "ksswsssk",
    "kssssggk..kgk......kgk......kgk......kgk",
    ".kssggk...kgk......kgk......kgk......kgk",
    "..kkkk...kggk.....kggk.....kggk.....kggk",
    ".........kkkk.....kkkk.....kkkk.....kkkk",
)
FERROX_STRIDE = (
    "ksswsssk",
    "kssssggk...kgk......kgk......kgk......kgk",
    ".kssggk....kgk.....kgk......kgk......kgk",
    "..kkkk.....kggk...kggk......kggk......kggk",
    "...........kkkk...kkkk......kkkk......kkkk",
)


def ferrox(eyes: Rows, legs: Rows) -> Rows:
    return framed(FERROX_WIDTH, FERROX_SHELL + eyes + FERROX_JAW + legs)


FERROX_FRAMES = (ferrox(FERROX_EYES, FERROX_LEGS), ferrox(FERROX_GLARE, FERROX_STRIDE))
