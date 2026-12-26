from retrospeedlab.games.fusehop.art import Rows

OTTIE_HEAD: Rows = (
    "................",
    ".....ddddd......",
    "....dooooodd....",
    "...doooooowwd...",
    "...dddddddddd...",
    "....dwwwkkwd....",
    "....dwwwwwwd....",
    ".....dwwxwd.....",
)
OTTIE_SOOT_HEAD: Rows = (
    *OTTIE_HEAD[:5],
    "....dwswkkwd....",
    "....dwwwwswd....",
    ".....dsxxwd.....",
)
OTTIE_BODY: Rows = (
    "....deeeeeed....",
    "...deeemmeeed...",
    "...dweemmeewd...",
    "....deeeeeed....",
    "....deeddeed....",
)
OTTIE_FEET: Rows = ("....dbbddbbd....", "....dbbddbbd....", ".....dd..dd.....")
OTTIE_STEP_FEET: Rows = ("....dbbd.dbbd...", "...dbbd...dbbd..", "....dd.....dd...")
OTTIE_CHEER_BODY: Rows = (
    "..wdeeeeeedw....",
    "..deeemmeeed....",
    "...deemmeed.....",
    "....deeeeeed....",
    "....deeddeed....",
)
OTTIE: Rows = (*OTTIE_HEAD, *OTTIE_BODY, *OTTIE_FEET)
OTTIE_STEP: Rows = (*OTTIE_HEAD, *OTTIE_BODY, *OTTIE_STEP_FEET)
OTTIE_SOOT: Rows = (*OTTIE_SOOT_HEAD, *OTTIE_BODY, *OTTIE_FEET)
OTTIE_CHEER: Rows = (
    "..w..........w..",
    "..wdddddd....w..",
    "..dooooooddd.d..",
    "..doooooowwdd...",
    "...dddddddddd...",
    "....dwswkkwd....",
    "....dwwwwswd....",
    ".....dsxxwd.....",
    "...deeeeeeed....",
    "..deeemmeeed....",
    "...deemmeeed....",
    "....deeeeeed....",
    "....deeddeed....",
    *OTTIE_FEET,
)
OTTIE_FLY: Rows = (
    *OTTIE_HEAD,
    "wddeeeeeeddw....",
    ".deeeemmeeed....",
    "...deemmeed.....",
    "....deeeeed.....",
    "...deed.deed....",
    "..dbbd...dbbd...",
    "..dbd.....dbd...",
    "...d.......d....",
)
SUNNY_TAIL: Rows = ("dooccod.", "doccood.", ".dddod..", "...d.d..")
SUNNY: Rows = ("...ddd..", "..doood.", "..dodoxx", ".dooood.", *SUNNY_TAIL)
SUNNY_SING: Rows = ("...ddd..", "..dooodx", "..dodod.", ".dooooox", *SUNNY_TAIL)
SUNNY_HIDE: Rows = ("........", "...ddd..", "..dooodd", ".doooocd", *SUNNY_TAIL)
SUNNY_PEEK: Rows = ("........", "...ddd..", "..dodood", ".doooocd", *SUNNY_TAIL)
TEACUP: Rows = ("........", "........", "dddddd..", "dwwwwddd", "dwkkwd.d", "dwwwwddd", ".dwwd...", "dddddd..")
NOTE: Rows = ("...dd...", "...dod..", "...dood.", "...do.d.", ".dddo...", "doood...", "dood....", ".dd.....")
HEART: Rows = ("........", ".dd.dd..", "dxxdxxd.", "dxxxxxd.", ".dxxxd..", "..dxd...", "...d....", "........")
