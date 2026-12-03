from retrospeedlab.games.zenith_rush.pixels import Rows, mirrored, swapped

SWIFTLET = mirrored(
    (
        "........",
        ".......y",
        "......kb",
        "......bw",
        "..kk.kbw",
        ".kcbkbbw",
        "kcbbbbbw",
        "cbbsbbbw",
        "bbs..kbw",
        "bs....kb",
        "s.....kb",
        "......kb",
        ".....kbk",
        "....kb..",
        "....b...",
        "........",
    )
)
SHADE = {"w": "s", "s": "g"}
LIGHT = {"s": "w", "g": "s"}


def banked(rows: Rows) -> Rows:
    half = len(rows[0]) // 2
    return tuple("".join(swapped((row[:half],), SHADE)) + "".join(swapped((row[half:],), LIGHT)) for row in rows)


SWIFTLET_LEFT = banked(SWIFTLET)
SWIFTLET_RIGHT = tuple(row[::-1] for row in SWIFTLET_LEFT)
SWIFTLET_FRAMES = (SWIFTLET, SWIFTLET_LEFT, SWIFTLET_RIGHT)

WAKE_FRAMES = (
    (
        "w..w",
        "c..c",
        ".cc.",
        "....",
        ".c..",
        "....",
    ),
    (
        "c..c",
        ".cc.",
        "c..c",
        "....",
        "..c.",
        "....",
    ),
)

REFLECTED_FRAMES = (
    (
        "...ccc...",
        "..cwwwc..",
        ".cwwywwc.",
        "cwwyyywwc",
        "cwyyyyywc",
        "cwwyyywwc",
        ".cwwywwc.",
        "..cwwwc..",
        "...ccc...",
    ),
    (
        "....c....",
        "..ccwcc..",
        ".cwwwwwc.",
        ".cwwywwc.",
        "cwwyyywwc",
        ".cwwywwc.",
        ".cwwwwwc.",
        "..ccwcc..",
        "....c....",
    ),
)

LIFE_ICON = (
    "...yy...",
    "...bb...",
    ".kbwwbk.",
    "cbbwwbbc",
    "b..bb..b",
    "...bb...",
    "..b..b..",
    "........",
)

SHOT_FRAMES = (
    (
        ".ww.",
        "wyyw",
        ".yy.",
        ".yy.",
        ".oo.",
        "..o.",
    ),
    (
        ".ww.",
        ".yy.",
        "wyyw",
        ".yy.",
        ".o..",
        ".o..",
    ),
)

PELLET_FRAMES = (
    (
        ".rrr.",
        "rwwwr",
        "rwwwr",
        "rwwwr",
        ".rrr.",
    ),
    (
        ".mmm.",
        "mrwrm",
        "mwwwm",
        "mrwrm",
        ".mmm.",
    ),
)

ORB_FRAMES = (
    (
        "..rrr..",
        ".rmmmr.",
        "rmwwwmr",
        "rmwwwmr",
        "rmwwwmr",
        ".rmmmr.",
        "..rrr..",
    ),
    (
        "..mmm..",
        ".mrrrm.",
        "mrwwwrm",
        "mrwwwrm",
        "mrwwwrm",
        ".mrrrm.",
        "..mmm..",
    ),
)

NEEDLE_FRAMES = (
    (
        ".r.",
        "rwr",
        "rwr",
        "rwr",
        "rwr",
        "rwr",
        ".w.",
        ".w.",
    ),
    (
        ".m.",
        "mwm",
        "rwr",
        "rwr",
        "rwr",
        "mwm",
        ".w.",
        ".r.",
    ),
)

BOOM_FRAMES = (
    (
        "................",
        "................",
        "......yy........",
        ".....ywwy..y....",
        "....ywwwwyyo....",
        "...ywwwwwwwo....",
        "...ywwwwwwwyo...",
        "..oywwwwwwwwyo..",
        "..oywwwwwwwwy...",
        "...ywwwwwwwyo...",
        "...oywwwwwyyo...",
        "....oyywwyo.....",
        ".....ooyyo......",
        "......ooo.......",
        "................",
        "................",
    ),
    (
        "................",
        ".....o..oo......",
        "....oyooyyo..o..",
        "...oyyyyyyyooy..",
        "..oyyywwyyyyyo..",
        "..oyywwwwwyyyo..",
        ".oyyywwwwwwyyoo.",
        ".oyywwwwwwwyyyo.",
        ".ooyywwwwwwyyyo.",
        "..oyyywwwwyyyo..",
        "..ooyyyyyyyyoo..",
        "...ooyyyyyyoo...",
        "..o.ooyyyyoo.o..",
        ".....ooooooo....",
        "......o..o......",
        "................",
    ),
    (
        "....d......d....",
        "..d..rrd.rr..d..",
        "....rooorroor...",
        "..rroooyyoooor..",
        ".rroooyyyyooorr.",
        "..rooyy..yyoor..",
        ".droyy....yyord.",
        ".rooy......yoor.",
        ".rooy......yoor.",
        ".droyy....yyord.",
        "..rooyy..yyoor..",
        ".rroooyyyyooorr.",
        "..rroooooooorr..",
        "....rrorroorr...",
        "..d..rd..drr.d..",
        "....d......d....",
    ),
)

PUFF_FRAMES = (
    (
        "........",
        "...w....",
        "..wyw...",
        ".wyyyw..",
        "..wyw...",
        "...w....",
        "........",
        "........",
    ),
    (
        "........",
        ".y...y..",
        "...o....",
        "..o.o...",
        "...o....",
        ".y...y..",
        "........",
        "........",
    ),
)

TINK_FRAMES = (
    (
        "...w....",
        "...w....",
        "..sws...",
        "wwwwwww.",
        "..sws...",
        "...w....",
        "...w....",
        "........",
    ),
    (
        "w.....w.",
        ".s...s..",
        "........",
        "...w....",
        "........",
        ".s...s..",
        "w.....w.",
        "........",
    ),
)
