from retrospeedlab.games.sluicewell.art import KEEPER, Rows

WREN_STEP: Rows = (*KEEPER[:12], "..dd..dd..", ".dd....dd.", ".kk....kk.", "kkk....kkk")
WREN_SHOUT: Rows = (
    "...nnnn...",
    "..nnnnnn..",
    ".nnnnnnnn.",
    "...wwww...",
    "...wnwn...",
    "..mwnnwm..",
    ".mddddddm.",
    ".dddddddd.",
    ".dyddddyd.",
    ".dddddddd.",
    ".dyddddyd.",
    "..dddddd..",
    *KEEPER[12:],
)
WREN_CHEER: Rows = (
    "w........w",
    "d..nnnn..d",
    "dknnnnnnkd",
    ".dnnnnnnd.",
    "..dwwwwd..",
    "...wnwn...",
    "...wnnw...",
    "..dddddd..",
    ".dddddddd.",
    ".dyddddyd.",
    ".dddddddd.",
    ".dyddddyd.",
    "..dddddd..",
    *KEEPER[12:],
)
DOT_HEAD: Rows = (
    ".....hh.....",
    "....hhhh....",
    "...hhhhhh...",
    "..mhhhhhhm..",
    "..mwwwwwwm..",
)
DOT_EYES, DOT_SHUT = "..wwnwwnww..", "..wnnwwnnw.."
DOT_CHEEKS = ("..wrwwwwrw..", "...wwwwww...")
DOT_COAT: Rows = (
    "..yyyyyyyy..",
    ".yyyyoyyyyy.",
    ".yyyyoyyyyy.",
    ".wyyyoyyyyw.",
    "..yyyoyyyy..",
    "..yyyyyyyy..",
    "...kk..kk...",
    "..kkk..kkk..",
)
DOT: Rows = (*DOT_HEAD, DOT_EYES, *DOT_CHEEKS, *DOT_COAT)
DOT_WAVE: Rows = (
    *DOT_HEAD,
    "..wwnwwnww.w",
    "..wrwwwwrw.y",
    "...wwwwww.yy",
    "..yyyyyyyyy.",
    ".yyyyoyyyy..",
    *DOT_COAT[2:],
)
DOT_HUG: Rows = (
    *DOT_HEAD,
    DOT_SHUT,
    *DOT_CHEEKS,
    "..yykyykyy..",
    ".yykooookyy.",
    ".yooonoonoy.",
    ".ywowwwwowy.",
    "..yyowwnoy..",
    "..yyyooyyy..",
    *DOT_COAT[-2:],
)
BISCUIT_BODY: Rows = (
    "..oooooooo..",
    "..oooooooo..",
    "..owwwwwoo..",
    "..o.o..o.o..",
    "..k.k..k.k..",
)
BISCUIT: Rows = ("........kk..", ".......ooooo", "o......oonoo", ".o.....oowwn", *BISCUIT_BODY)
BISCUIT_WAG: Rows = ("o.......kk..", ".o.....ooooo", "..o....oonoo", "..o....oowwn", *BISCUIT_BODY)
