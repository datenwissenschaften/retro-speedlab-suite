from retrospeedlab.games.zenith_rush.pixels import mirrored, swapped

GNAT_BODY = (
    ".....kkk",
    "....kvmm",
    "...kvmmm",
    "...kvmmm",
    "...kvmym",
    "...kvmym",
    "....kvmm",
    ".....kkr",
    "......kr",
)
GNAT_FRAMES = (
    mirrored(
        (
            "........",
            ".kk.....",
            "kwsk....",
            "ksssk...",
            ".ksssk..",
            "..ksskkk",
            *GNAT_BODY[1:],
            "........",
            "........",
        )
    ),
    mirrored(
        (
            "........",
            "........",
            "........",
            "........",
            "........",
            *GNAT_BODY[:2],
            ".kkkvmmm",
            "ksssvmmm",
            "kwsskmym",
            ".ksskmym",
            "..kk.kmm",
            *GNAT_BODY[7:],
            "........",
            "........",
        )
    ),
)

DARTER = mirrored(
    (
        "........",
        ".k......",
        ".kek...k",
        "..kek.ke",
        "..ktekee",
        "...ktewe",
        "....ktwe",
        "....ktwe",
        "....ktew",
        ".....kte",
        ".....kte",
        "......ky",
        "......ky",
        ".......k",
        "........",
        "........",
    )
)
DARTER_FRAMES = (DARTER, swapped(DARTER, {"e": "t", "t": "e", "y": "w"}))

POD_SHELL = (
    "........",
    ".....kkk",
    "...kksss",
    "..ksswww",
    ".ksswsss",
    ".ksssggg",
    "kssggkkk",
)
POD_BASE = (
    ".ksggkkk",
    ".kgggggg",
    "..kggddd",
    "...kkgdd",
    ".....kkk",
    "........",
)
POD_FRAMES = (
    mirrored((*POD_SHELL, "ksggkggg", "ksggkkkk", "ksggkggg", *POD_BASE)),
    mirrored((*POD_SHELL, "ksggkrrr", "ksggkrww", "ksggkrrr", *POD_BASE)),
)

LANCER = mirrored(
    (
        "........",
        "........",
        "........",
        "kk......",
        "kokk....",
        ".koookkk",
        ".kyyoooo",
        "..kkyyyw",
        "....kkyw",
        "......kr",
        "......kr",
        "......kr",
        ".......r",
        ".......w",
        "........",
        "........",
    )
)
LANCER_FRAMES = (LANCER, swapped(LANCER, {"o": "y", "y": "o"}))

SHELL = mirrored(
    (
        "........",
        ".k......",
        "kskk.kkk",
        "kwsskssw",
        ".kswsgsw",
        "kswssgss",
        "ksssgsss",
        "kgssgssg",
        "kggsgsgg",
        "kgggkkkk",
        ".kgkmmmm",
        "..kkrrrw",
        "...kkkkk",
        "..k.k..k",
        "........",
        "........",
    )
)
SHELL_FRAMES = (SHELL, swapped(SHELL, {"m": "r", "r": "m"}))

TURRET = mirrored(
    (
        "........",
        "...kkkkk",
        "..kddddd",
        ".kddgggg",
        "kddgkkkk",
        "kdgkssss",
        "kdgkswww",
        "kdgksrrw",
        "kdgksrrs",
        "kdgkssss",
        "kddgkkkk",
        ".kddggkw",
        "..kdddkw",
        "...kkkkw",
        ".......w",
        "........",
    )
)
TURRET_FRAMES = (TURRET, swapped(TURRET, {"r": "y", "w": "y"}))

STORM = mirrored(
    (
        "........",
        "....kkk.",
        "..kkvvvk",
        ".kvvwvvv",
        "kvwvvvvv",
        "kvvvvdvv",
        "kvvddkyy",
        "kdddkyyw",
        ".kddkyyy",
        "..kdddkk",
        "...kkddd",
        "......ky",
        ".....ky.",
        "......y.",
        "........",
        "........",
    )
)
STORM_FRAMES = (STORM, swapped(STORM, {"y": "w", "w": "y", "v": "m"}))

MINE = mirrored(
    (
        ".......k",
        ".......s",
        "..k....s",
        "...s.kkk",
        "....kggg",
        "...kgsgg",
        "...kgggg",
        "kssggggr",
        "kssggggr",
        "...kgggg",
        "...kgdgg",
        "....kggg",
        "...s.kkk",
        "..k....s",
        ".......s",
        ".......k",
    )
)
MINE_FRAMES = (MINE, swapped(MINE, {"r": "y"}))

HAULER = mirrored(
    (
        "................",
        "....kkkkkkkkkkkk",
        "...kggggggggggss",
        "..kgsssssssssssw",
        ".kgsoooooooossss",
        "kgssggggggggssgg",
        "kgsgkkkkkkkksskk",
        "kgsgkdddddddksrr",
        "kgsgkdmdmdmdksrr",
        "kgsgkdddddddksss",
        "kgssgkkkkkkkkssg",
        ".kgssoooooooossg",
        "..kgggggggggggss",
        "...kkkkyykkkkkkk",
        "......yy........",
        "................",
    )
)
HAULER_FRAMES = (HAULER, swapped(HAULER, {"y": "o", "r": "y"}))

FENCE_NODE_FRAMES = (
    (
        "..kk..",
        ".kssk.",
        "kscwsk",
        "kswcsk",
        ".kssk.",
        "..kk..",
    ),
    (
        "..kk..",
        ".kssk.",
        "kswwsk",
        "kswwsk",
        ".kssk.",
        "..kk..",
    ),
)
