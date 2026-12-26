from retrospeedlab.games.blinkwisp.art import FEET, HOOD, SIDE_CLOAK, SIDE_STAND

JAR = (
    "................",
    ".....kkkkkk.....",
    "....kbbbbbbk....",
    "....kyyyyyyk....",
    "....kkkkkkkk....",
    "...kl......lk...",
    "..kl.w......lk..",
    "..kl.w......lk..",
    "..klw.......lk..",
    "..klw.......lk..",
    "..kl........lk..",
    "..kl........lk..",
    "..kl........lk..",
    "...kl......lk...",
    "....kllllllk....",
    ".....kkkkkk.....",
)
SMALL_JAR = (
    "..kkkk..",
    ".kbyybk.",
    ".l.cc.l.",
    "l.cwwc.l",
    "l.cwwc.l",
    "l..cc..l",
    ".l....l.",
    "..llll..",
)
LANTERN_TOP = (
    "......kkkk......",
    ".....kyyyyk.....",
    ".....k....k.....",
    "....kkkkkkkk....",
    "...kyyyyyyyyk...",
    "...kkkkkkkkkk...",
)
LANTERN_BASE = (
    "...kl..kk..lk...",
    "...kkkkkkkkkk...",
    "...kyyyyyyyyk...",
    "....kkkkkkkk....",
)
LOW_FLAME = (
    "...kl......lk...",
    "...kl......lk...",
    "...kl......lk...",
    "...kl..o...lk...",
    "...kl.oyo..lk...",
    "...kl.oyo..lk...",
)
HIGH_FLAME = (
    "...kl..o...lk...",
    "...kl.oyo..lk...",
    "...kl.oyyo.lk...",
    "...klowwyo.lk...",
    "...kl.oywo.lk...",
    "...kl..yy..lk...",
)
LANTERN_FRAMES = (LANTERN_TOP + LOW_FLAME + LANTERN_BASE, LANTERN_TOP + HIGH_FLAME + LANTERN_BASE)
NOTE_FRAMES = (
    (
        "....kk..",
        "...kyyk.",
        "...kykyk",
        "...kk.kk",
        ".kkyk...",
        "kyyyk...",
        "kyyk....",
        ".kk.....",
    ),
    (
        "..kkkkkk",
        "..kyyyyk",
        "..kykkyk",
        "..kyk.yk",
        ".kkyk.yk",
        "kyyykyyk",
        "kyykkyk.",
        ".kk..k..",
    ),
)
HUM_HEAD = (
    "................",
    ".....kkkk.......",
    "....krrrrkk.....",
    "...krrrrrrrk....",
    "..krriirrrrrk...",
    "..krrrrrkkkkk...",
    "..krrrrkwwwwk...",
    "..kkrrrkwkkwk...",
    "...krrrkwwwkk...",
)
PROMISE_CLOAK = (
    "...kkkrrrrrkkk..",
    "..kwkrrrkwkrkk..",
    "..kkkrrrkkkrk...",
    "....krrrrrrrk...",
)
NELL_FRAMES = (HUM_HEAD + SIDE_CLOAK + SIDE_STAND, HOOD + PROMISE_CLOAK + FEET)
