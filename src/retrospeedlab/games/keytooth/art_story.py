from retrospeedlab.games.keytooth.art import TINE_DOWN

TINE_ASLEEP = (*TINE_DOWN[:4], "..kyyyyyyyyyyk..", "..kykkyyyykkyk..", *TINE_DOWN[6:])
TINE_WINK = (*TINE_DOWN[:4], "..kyyyyyyykyyk..", "..kykkyyyykyyk..", *TINE_DOWN[6:])
SMUDGE_HEAD = (
    "................",
    ".........k...k..",
    "........kik.kik.",
    "........ksskssk.",
    "........ksssssk.",
)
SMUDGE_EYES = "........ksysysk."
SMUDGE_EYES_SHUT = "........kkksskk."
SMUDGE_FACE = (
    "........ksswssk.",
    ".........kwwwk..",
)
SMUDGE_TAIL_DOWN = (
    ".........kswsk..",
    "........kswwsk..",
    "......kksswwsk..",
    ".kk..ksssswwsk..",
    "kmsk.kssssssssk.",
    "ks.kksssssssssk.",
    ".kssssmssmssssk.",
    "..kkkkkkkkkkkkk.",
)
SMUDGE_TAIL_UP = (
    ".........kswsk..",
    "kk......kswwsk..",
    "ksk...kksswwsk..",
    ".ksk.ksssswwsk..",
    "..kskssssssssk..",
    "...kssssssssssk.",
    "..kssssmssmsssk.",
    "..kkkkkkkkkkkkk.",
)
SMUDGE = (*SMUDGE_HEAD, SMUDGE_EYES, *SMUDGE_FACE, *SMUDGE_TAIL_DOWN)
SMUDGE_FLICK = (*SMUDGE_HEAD, SMUDGE_EYES, *SMUDGE_FACE, *SMUDGE_TAIL_UP)
SMUDGE_PURR = (*SMUDGE_HEAD, SMUDGE_EYES_SHUT, *SMUDGE_FACE, *SMUDGE_TAIL_UP)
SMUDGE_CURL = (
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "...........k..k.",
    "..........kik.ik",
    "....kkkkkkkssssk",
    "...ksssssskskskk",
    "..kssmssssksswsk",
    ".kssssssssskwwk.",
    ".kwwwwwssssssk..",
    "..kkwwwwwwwwk...",
    "....kkkkkkkk....",
)
KITTEN = (
    "........",
    ".k....k.",
    "kik..kik",
    "kmmmmmmk",
    "kmymmymk",
    "kmmwwmmk",
    ".kmmmmk.",
    "..k..k..",
)
KITTEN_HOP = (
    ".k....k.",
    "kik..kik",
    "kmmmmmmk",
    "kmymmymk",
    "kmmwwmmk",
    "kkmmmmkk",
    "........",
    "........",
)
RING_KEY = (
    "..kkkk..",
    ".kwwwwk.",
    "kwwkkwwk",
    "kwwkkwwk",
    ".kwwwwk.",
    "..kwwk..",
    "...kwk..",
    "...kwk..",
    "...kwk..",
    "...kwk..",
    "...kwkk.",
    "...kwwk.",
    "...kwk..",
    "...kwwk.",
    "...kwkk.",
    "...kkk..",
)
