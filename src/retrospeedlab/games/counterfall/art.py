Rows = tuple[str, ...]

KIT_STAND = (
    "...kkkk...",
    "..kyyyyk..",
    ".kywyyyok.",
    ".kyyyyyok.",
    "kkkkkkkkkk",
    ".kwckwckk.",
    ".kwwwwwwk.",
    "..kwwwwk..",
    ".krrrrrrk.",
    "kttrrtttk.",
    "kttttttttk",
    "kdttttttdk",
    ".kttttttk.",
    ".kddkkddk.",
    ".kdk..kdk.",
    ".kkk..kkk.",
)
KIT_STRIDE = (
    "...kkkk...",
    "..kyyyyk..",
    ".kywyyyok.",
    ".kyyyyyok.",
    "kkkkkkkkkk",
    ".kwckwckk.",
    ".kwwwwwwk.",
    "..kwwwwk..",
    ".krrrrrrk.",
    "kttrrtttk.",
    "kttttttttk",
    "kdttttttdk",
    ".kttttttk.",
    ".kdk..kdk.",
    "kdk....kdk",
    "kk......kk",
)
KIT_PASS = (
    "...kkkk...",
    "..kyyyyk..",
    ".kywyyyok.",
    ".kyyyyyok.",
    "kkkkkkkkkk",
    ".kwckwckk.",
    ".kwwwwwwk.",
    "..kwwwwk..",
    ".krrrrrrk.",
    "kttrrtttk.",
    "kttttttttk",
    "kdttttttdk",
    ".kttttttk.",
    "...kddk...",
    "...kddk...",
    "...kkkk...",
)
KIT_FALL = (
    "...kkkk...",
    "..kyyyyk..",
    ".kywyyyok.",
    ".kyyyyyok.",
    "kkkkkkkkkk",
    ".kwckwckk.",
    "rkwwwwwwk.",
    "r.kwwwwk..",
    ".krrrrrrk.",
    "kttttttttk",
    "kttttttttk",
    ".kttttttk.",
    "..kttttk..",
    "..kdkkdk..",
    "..kd..dk..",
    "..kk..kk..",
)
KIT_FRAMES = (KIT_STAND, KIT_STRIDE, KIT_PASS, KIT_FALL)

BALLAST = (
    ".....kkkkkk.....",
    "....ksslllsk....",
    "....ksk..ksk....",
    ".kkkkkkkkkkkkkk.",
    "kwllllllllllllsk",
    "klssssssssssssdk",
    "klsdddsssdddssdk",
    "klswwkssswwkssdk",
    "klssssssssssssdk",
    "klsskwwwwwwkssdk",
    "klssskkkkkksssdk",
    "klswssssssssswdk",
    "klssssssssssssdk",
    "kldddddddddddddk",
    "kdddddddddddddkk",
    ".kkkkkkkkkkkkkk.",
)
BALLAST_HOT = tuple(row.replace("d", "r").replace("w", "y") for row in BALLAST)

SPIKE_UP = (
    "........",
    "........",
    ".r...r..",
    ".w...w..",
    "wwl.wwl.",
    "wwl.wwl.",
    "wlllwlll",
    "ssssssss",
)

BELL = (
    "...kk...",
    "..kyyk..",
    ".kyyyyk.",
    ".kywyyk.",
    ".kyyyyk.",
    "kyyyyyok",
    "kkkkkkkk",
    "...kk...",
)
GATE = (
    "kbokbokb",
    "kbokbokb",
    "kkkkkkkk",
    "kbokbokb",
    "kbokbokb",
    "kbokbokb",
    "kkkkkkkk",
    "kbokbokb",
)
PLATE = (
    "kkkkkkkk",
    "klrrrrlk",
    "kssssssk",
    "kdsssssk",
    "kddddddk",
    "kdkdkdkk",
    "kkkkkkkk",
    "kdkdkdkk",
)
PLATE_PRESSED = tuple(row.replace("r", "e") for row in PLATE)
GLASS = (
    "tttttttt",
    "tccwcctt",
    "tcwccctt",
    "tccccctt",
    "tcccccwt",
    "tccccwct",
    "tccccctt",
    "tttttttt",
)
BELT_FRAMES = tuple(
    (
        "kkkkkkkk",
        "".join("y" if (column + shift) % 4 == 0 else "s" for column in range(8)),
        "".join("o" if (column + shift) % 4 == 0 else "d" for column in range(8)),
        "kkkkkkkk",
        "kslkkslk",
        "klskklsk",
        "kkkkkkkk",
        "kddddddk",
    )
    for shift in range(4)
)
SKULL = (
    ".kkkkk..",
    "kwwwwwk.",
    "kwkwkwk.",
    "kwwwwwk.",
    ".kwkwk..",
    ".kkkkk..",
    "........",
    "........",
)
FLIP_ICON = (
    "..kyk...",
    ".kyyyk..",
    "kyyyyyk.",
    "...y....",
    "...c....",
    "kccccck.",
    ".kccck..",
    "..kck...",
)
PIP_FULL = (
    "kkkkk...",
    "kyyok...",
    "kyyok...",
    "kooob...",
    "kkkkk...",
    "........",
    "........",
    "........",
)
PIP_EMPTY = tuple(row.replace("y", "d").replace("o", "d").replace("b", "k") for row in PIP_FULL)
WALL_A = (
    "ssskssss",
    "sddksddd",
    "sddksddd",
    "kkkkkkkk",
    "sssssssk",
    "sddddddk",
    "sddddddk",
    "kkkkkkkk",
)
WALL_B = (
    "sssssssk",
    "sddddddk",
    "sddddddk",
    "kkkkkkkk",
    "ssskssss",
    "sddksddd",
    "sddksddd",
    "kkkkkkkk",
)
WALL_DEEP = (
    "dkkkdkkk",
    "kdkkkdkk",
    "kkdkkkdk",
    "kkkdkkkd",
    "dkkkdkkk",
    "kdkkkdkk",
    "kkdkkkdk",
    "kkkdkkkd",
)
