from retrospeedlab.games.drumfort.art_bits import PIM, PIM_CRANK
from retrospeedlab.games.drumfort.pixels import framed, replaced

NIGHTCAP_HEAD = (
    "...kkkkk....",
    "..kuwuuukk..",
    ".kuuuuwuuuk.",
    ".kwwwwwwwkuk",
    "..kwwkwwk.ku",
    "..kwkwwkw.yy",
    "..kwwwwwk.yy",
)
YAWN_HEAD = replaced(NIGHTCAP_HEAD, 4, ("..kwwwwwk.ku", "..kkkwkkw.yy", "..kwwkkwk.yy"))
TUNE_ARMS = (
    ".wksssssk...",
    "..kgsgsgkw..",
    "..kuuuuuk...",
    ".kuuyuuuuk..",
    "..kuuuuuk...",
    "..kuuuuuk...",
)
TUNE_ARMS_LEFT = (
    "wksssssk....",
    ".kgsgsgkw...",
    "..kuuuuuk...",
    ".kuuyuuuuk..",
    "..kuuuuuk...",
    "..kuuuuuk...",
)
CLOSED_EYES = ("..kwwwwwk...", "..kkwwkkw...")
LOW_EYES = ("..kwwwwwk...", "..kwwwwwkw..", "..kwkwwkw...")
SITTING_LEGS = ("..knnnnnnkgk", "...kkkkkkkkk")
PIM_NIGHTCAP = replaced(PIM, 0, NIGHTCAP_HEAD)
PIM_YAWN = replaced(PIM, 0, YAWN_HEAD)
PIM_OILING = replaced(PIM_CRANK, 0, NIGHTCAP_HEAD)
PIM_TUNE = replaced(PIM, 6, TUNE_ARMS)
PIM_TUNE_LEFT = replaced(replaced(PIM, 6, TUNE_ARMS_LEFT), 4, CLOSED_EYES)
PIM_SIT = ("." * 12, "." * 12, *PIM[:12], *SITTING_LEGS)
PIM_SIT_LOW = replaced(PIM_SIT, 6, LOW_EYES)
PIM_SIT_TUNE = replaced(PIM_SIT, 8, TUNE_ARMS)
PIM_SIT_TUNE_LEFT = replaced(replaced(PIM_SIT, 8, TUNE_ARMS_LEFT), 6, CLOSED_EYES)
PIM_STORY = (
    PIM_NIGHTCAP,
    PIM_OILING,
    PIM_YAWN,
    PIM_TUNE,
    PIM_TUNE_LEFT,
    PIM_SIT,
    PIM_SIT_LOW,
    PIM_SIT_TUNE,
    PIM_SIT_TUNE_LEFT,
)

BRISTLE = framed(
    16,
    (
        "....k.k.k.......",
        "...kmkmkmk......",
        "..kmnmnmnmk.....",
        ".kmnmnmnmnmkk...",
        "kmnmnmnmnmkwwk..",
        "kmnmnmnmnkwwkwk.",
        "kmnmnmnmkwwwwwwk",
        "kmnmnmnmkwwwwwkk",
        ".kppppppkwwwk...",
        "..kkkkkkkkkk....",
        "...kwk...kwk....",
    ),
)
BRISTLE_STEP = replaced(BRISTLE, 10, ("....kwk.kwk.....",))
BRISTLE_ASLEEP = framed(
    16,
    (
        "................",
        "....k.k.k.......",
        "...kmkmkmkk.....",
        "..kmnmnmnmnk....",
        ".kmnmnmnmnmnk...",
        "kmnmnmnmnmnkwk..",
        "kmnmnmnmnmkwwwk.",
        "kmnmnmnmnkwkkwk.",
        ".kppppppkkwwwk..",
        "..kkkkkkkkkkk...",
        "................",
    ),
)
HOGLET = ("..k.k...", ".kmkmk..", "kmnmnkk.", "kmnmkwkw", "kmnmkwwk", ".kkkkkk.", "..k..k..")
HOGLET_STEP = replaced(HOGLET, 6, ("...k.k..",))
HOGLET_ASLEEP = ("..k.k.k...", ".kmkmkmkk.", "kmnmnmnkwk", "kmnmnmkwkk", "kmnmnmkwwk", ".kkkkkkkk.")
HEDGEHOGS = (BRISTLE, BRISTLE_STEP, BRISTLE_ASLEEP, HOGLET, HOGLET_STEP, HOGLET_ASLEEP)

APPLE = ("...nd..", ".kknkk.", "krrrrok", "krrrrrk", "krrrrrk", ".krrrk.", "..kkk..")
NOTE = ("..yy.", "..yky", "..y..", "..y..", "yyy..", "yyy..")
NIGHTCAP = (".kkkk.....", "kuuuukk...", "kuwuuuukky", "kwwwwwwkyy")
