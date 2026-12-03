Rows = tuple[str, ...]


def mirrored(halves: Rows) -> Rows:
    return tuple(half + half[-2::-1] for half in halves)


MOTH_OPEN = mirrored(
    (
        "...m..",
        "....m.",
        "uu..wm",
        "upuuwm",
        "uppppm",
        "upppum",
        ".uupum",
        "..uu.m",
        ".....m",
    )
)
MOTH_SHUT = mirrored(
    (
        "...m..",
        "....m.",
        "....wm",
        "...uwm",
        "..upum",
        "..uppm",
        "..upum",
        "...uum",
        ".....m",
    )
)
QUEEN_OPEN = mirrored(
    (
        "....m....",
        ".....m...",
        "uuu...y.y",
        "uyyuu.wyy",
        "uyryyuwwm",
        "uyyyyuuwm",
        "upppppuwm",
        ".upprppum",
        "..uupppum",
        "....uuu.m",
        "........m",
    )
)
QUEEN_SHUT = mirrored(
    (
        "....m....",
        ".....m...",
        "......y.y",
        ".....uwyy",
        "....uywwm",
        "...uyryym",
        "...uyyywm",
        "...uppuwm",
        "....uppum",
        ".....uuum",
        "........m",
    )
)
BOBBIN_A = (
    ".bbbbbbb.",
    "bwbbbbbwb",
    ".yyyyyyy.",
    ".yryyyry.",
    ".yyyyyyy.",
    ".yryyyry.",
    ".yyyyyyy.",
    "bwbbbbbwb",
    ".bbbbbbb.",
)
BOBBIN_B = (
    ".bbbbbbb.",
    "bwbbbbbwb",
    ".yryyyry.",
    ".yyyyyyy.",
    ".yryyyry.",
    ".yyyyyyy.",
    ".yryyyry.",
    "bwbbbbbwb",
    ".bbbbbbb.",
)
SNIPS_OPEN = mirrored(
    (
        "v....",
        ".v...",
        "..v..",
        "...v.",
        "....y",
        "...v.",
        ".rrr.",
        "r..r.",
        ".rrr.",
    )
)
SNIPS_SHUT = mirrored(
    (
        "....v",
        "....v",
        "...vv",
        "...vv",
        "....y",
        "...v.",
        ".rrr.",
        "r..r.",
        ".rrr.",
    )
)
PIN = (
    ".ppp.",
    "pwppp",
    "ppppp",
    ".ppp.",
    "..v..",
    "..v..",
    "..v..",
)
THIMBLE = (
    ".vvvvv.",
    "vmvmvmv",
    "vvmvmvv",
    "vmvmvmv",
    "vvmvmvv",
    "vvvvvvv",
    "lllllll",
)
SPOOL = (
    "bbbbbbb",
    ".yyyyy.",
    ".ywyyy.",
    ".yyyyy.",
    ".yywyy.",
    ".yyyyy.",
    ".ywyyy.",
    ".yyyyy.",
    "bbbbbbb",
)
