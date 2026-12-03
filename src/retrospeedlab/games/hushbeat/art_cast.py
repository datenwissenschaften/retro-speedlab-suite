Rows = tuple[str, ...]


def mirror(half: Rows) -> Rows:
    return tuple(row + row[::-1] for row in half)


def swap(rows: Rows, start: int, replacement: Rows) -> Rows:
    return rows[:start] + replacement + rows[start + len(replacement) :]


JUNO_DOWN = mirror(
    (
        "........",
        "..kk....",
        ".kvvk...",
        ".kvpvk..",
        ".kvvvkkk",
        "kvvvvvvv",
        "kkkkkkkk",
        "kkkywkkk",
        "kvkkkkkk",
        "kvvvvvvp",
        ".kvvvvvv",
        "..krrrrr",
        "..kvvvvv",
        "..kvvvww",
        "..kvvk..",
        "..kkk...",
    )
)
JUNO_DOWN_STEP = swap(JUNO_DOWN, 14, ("..kvvk....kkk...", "..kkk..........."))
JUNO_UP = mirror(
    (
        "........",
        "..kk....",
        ".kvvk...",
        ".kvvvk..",
        ".kvvvkkk",
        "kvvvvvvv",
        "kkkkkkkk",
        "kvvvvvkr",
        "kvvvvvvr",
        "kvvvvvvv",
        ".kkkkkkk",
        ".kwwwwfk",
        "kwwwwwwf",
        "kfwwwwwf",
        ".kvvk.kf",
        "..kkk...",
    )
)
JUNO_UP_STEP = swap(JUNO_UP, 14, (".kvvk.kffk.kvvk.", "..kkk.......kk.."))
JUNO_SIDE = (
    "................",
    ".......kk..kk...",
    "......kvvkkvvk..",
    "......kvpvkvpvk.",
    ".....kvvvvvvvvk.",
    ".....kvvvvvvvvvk",
    ".....kkkkkkkkkkk",
    ".....kkkkkkkywkk",
    ".....kvkkkkkkkkk",
    ".....kvvvvvvvvpk",
    "......kvvvvvvvk.",
    ".kk....krrrrrk..",
    "kvvk..kvvvvvvk..",
    ".kvvkkvvvvvwwk..",
    "..kkkvvkvvkvvk..",
    ".....kkk.kkkkk..",
)
JUNO_SIDE_STEP = swap(JUNO_SIDE, 14, ("..kkkvvkvvvk....", ".....kkk.kkk...."))
JUNO_CAUGHT = mirror(
    (
        ".kk.....",
        "kwwk.kk.",
        "kwwkkvvk",
        ".kwkkvpv",
        ".kvkkvvv",
        ".kvvvvvv",
        "..kkkkkk",
        "..kkwwkk",
        "..kvkkkk",
        "..kvvvvp",
        "...kvvvv",
        "...krrrr",
        "...kvvvv",
        "...kvvvw",
        "...kvvk.",
        "...kkk..",
    )
)

GUARD_DOWN = mirror(
    (
        "....kkkk",
        "...kddds",
        "...kdddd",
        "..kddddd",
        "..kddddy",
        "..kkkkkk",
        "..kwwwww",
        "..kwwkww",
        "..kpwwww",
        "...kwkkk",
        "..kssssy",
        ".kssssss",
        ".kwssssy",
        "..kddddd",
        "..kddk..",
        "..kkkk..",
    )
)
GUARD_DOWN_STEP = swap(GUARD_DOWN, 14, ("..kddk....kkkk..", "..kkkk.........."))
GUARD_UP = mirror(
    (
        "....kkkk",
        "...kdddd",
        "...kdddd",
        "..kddddd",
        "..kddddd",
        "..kkkkkk",
        "..kbbbbb",
        "..kbbbbb",
        "...kbbbb",
        "..kkssss",
        ".ksssyky",
        ".ksssssy",
        ".kwssssy",
        "..kddddd",
        "..kddk..",
        "..kkkk..",
    )
)
GUARD_UP_STEP = swap(GUARD_UP, 14, ("..kddk....kkkk..", "..kkkk.........."))
GUARD_SIDE = (
    "......kkkk......",
    ".....kdddsk.....",
    ".....kddddk.....",
    "....kddddddk....",
    "....kdddddyk....",
    "....kkkkkkkkk...",
    ".....kbwwwwwk...",
    ".....kbwwwkwk...",
    ".....kbwwwwpk...",
    "......kwwkkkk...",
    "....kkssssssk...",
    "..kyksssssssyk..",
    "...kssssssswk...",
    ".....kdddddk....",
    ".....kddkddk....",
    ".....kkkkkkk....",
)
GUARD_SIDE_STEP = swap(GUARD_SIDE, 13, (".....kdddddk....", "....kddk.kddk...", "....kkkk.kkkk..."))

MAESTRO = (
    "..........kkkkkkkkkkkk..........",
    "........kkwwwwwwwwwwwwkk........",
    ".......kwwwwfwwwwwwfwwwwk.......",
    "......kwwfwwwwwwwwwwwwfwwk......",
    ".....kwwwwwkkkkkkkkkkwwwwwk.....",
    ".....kwwwkkyyyyyyyyyykkwwwk.....",
    "....kwwwkyyyyyyyyyyyyyykwwwk....",
    "....kwwkyyykkyyyyyykkyyykwwk....",
    "....kwwkyyyyyyyyyyyyyyyykwwk....",
    ".....kwkyykwwkyyyykwwkyykwk.....",
    ".....kkkyykkkkyyyykkkkyykkk.....",
    "......kkyyyyyyyooyyyyyyykk......",
    ".......kyyykkkkkkkkkkyyyk.......",
    ".......kyyyykwwwwwwkyyyyk.......",
    "........kkyyyyyyyyyyyykk........",
    "..........kkkkkkkkkkkk..........",
    "........kkkkkwwwwwwkkkkk........",
    "......kkkkkkkwwrrwwkkkkkkk......",
    ".....kkkkkkkkwrrrrwkkkkkkkk.....",
    "....kkkkkkkkkkwwwwkkkkkkkkkk....",
    "...kkkkdkkkkkkkwwkkkkkkkdkkkk...",
    "..kkkkddkkkkkkkwwkkkkkkkddkkkk..",
    "..kkkddkkkkkkkkyykkkkkkkkddkkk..",
    ".kwwkdkkkkkkkkkkkkkkkkkkkkdkwwk.",
    ".kwwkkkkkkkkkkkyykkkkkkkkkkkwwk.",
    "..kkkkkkkkkkkkkkkkkkkkkkkkkkkk..",
    "..kddddddddddddddddddddddddddk..",
    "..kdbbbbbbbbbbbbbbbbbbbbbbbbdk..",
    "..kdbyyyyyyyyyyyyyyyyyyyyyybdk..",
    "..kdbbbbbbbbbbbbbbbbbbbbbbbbdk..",
    "..kddddddddddddddddddddddddddk..",
    "..kkkkkkkkkkkkkkkkkkkkkkkkkkkk..",
)
MAESTRO_ANGRY = tuple(
    row.replace("kkyyyyyyyyyykk", "kkrrrrrrrrrrkk") if index == 5 else row for index, row in enumerate(MAESTRO)
)
BATON = (
    "......w.",
    ".....w..",
    "....w...",
    "...w....",
    "..y.....",
    ".yk.....",
    ".k......",
    "........",
)
