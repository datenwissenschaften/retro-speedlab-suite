from retrospeedlab.games.counterfall.art import KIT_STAND, Rows

HOB_HEAD = (
    "....kkkk....",
    "...kwwwwk...",
    "..kwwwwwwk..",
    ".klwkwwkwlk.",
    ".klwwwwwwlk.",
    ".kllllllllk.",
    "..kllllllk..",
    ".kbbkllkbbk.",
)
HOB_BODY = (
    "kbbbwwwwbbbk",
    "kbbbwwwwbbbk",
    "kwkbwwwwbkwk",
    "kk.kwwwwk.kk",
    "...kddddk...",
    "...kddddk...",
    "...kdkkdk...",
    "..kkk..kkk..",
)
HOB = (*HOB_HEAD, *HOB_BODY)
HOB_SAD = (
    *HOB_HEAD[:3],
    ".klwwwwwwlk.",
    ".klkkwwkklk.",
    *HOB_HEAD[5:],
    *HOB_BODY,
)
HOB_GLAD = (
    *HOB_HEAD[:3],
    ".klkwwwwklk.",
    ".klpwwwwplk.",
    *HOB_HEAD[5:],
    *HOB_BODY,
)
HOB_SIT = (
    *HOB_SAD[:8],
    *HOB_BODY[:2],
    "kwkddddddkwk",
    "..kdkkkkdk..",
    "..kk....kk..",
)
KID = (
    "..kkkk..",
    ".kvvvvk.",
    ".vwkwkv.",
    ".kwwwwk.",
    "..kwwk..",
    ".kppppk.",
    "kwppppwk",
    "kwppppwk",
    ".kppppk.",
    ".kddddk.",
    ".kdkkdk.",
    ".kd..dk.",
    ".kk..kk.",
)
KID_HOP = (*KID[:9], ".kddddk.", "kdk..kdk", "kk....kk", "........")
KIT_PROMISE = tuple("kttwwtttk." if index == 9 else row for index, row in enumerate(KIT_STAND))
CAP = (
    "...kkkk...",
    "..kbbbbk..",
    ".kbbobbbk.",
    "kooooooook",
)
SACK = (
    "...kkkkkk...",
    "..kwwwwwwk..",
    "...kkbbkk...",
    "..kwwwwwwk..",
    ".kwwwwwwwwk.",
    "kwwwlwwwwwwk",
    "kwwlwwwwwwwk",
    "kwwwwwwwlwwk",
    "kwwwwwwlwwwk",
    ".kwwwwwwwwk.",
    "..kkkkkkkk..",
)
SACK_EMPTY = (
    "..kkkk......",
    ".kwwwwkkkk..",
    "kwwlwwwwwwk.",
    "kwwwwwlwwwwk",
    ".kkkkkkkkkk.",
)
LOAF = (
    "..kkkkkk..",
    ".koyoyook.",
    "koooooooyk",
    "kbbbbbbbbk",
    ".kkkkkkkk.",
)
HEART = (
    ".kk.kk.",
    "kppkppk",
    "kpppppk",
    ".kpppk.",
    "..kpk..",
    "...k...",
)
NOTE = (
    "...kk.",
    "...kyk",
    "...k.k",
    "...k..",
    ".kkk..",
    "kyyk..",
    "kyyk..",
    ".kk...",
)
STORY_NAMES = (
    "Hob",
    "Hob sad",
    "Hob glad",
    "Hob sit",
    "Kid",
    "Kid hop",
    "Kit promise",
    "Cap",
    "Sack",
    "Sack empty",
    "Loaf",
    "Heart",
    "Note",
)
STORY_FRAMES: tuple[Rows, ...] = (
    HOB,
    HOB_SAD,
    HOB_GLAD,
    HOB_SIT,
    KID,
    KID_HOP,
    KIT_PROMISE,
    CAP,
    SACK,
    SACK_EMPTY,
    LOAF,
    HEART,
    NOTE,
)
