from retrospeedlab.games.deepset.art import TAM_HEAD, Rows

TAM_KNOCK: Rows = (*TAM_HEAD, ".kwwwwk.", "kcwwwkss", "kcwwwwk.", ".kcckgak", ".kckckwk", ".kk.kk..")
IVY_HEAD: Rows = (
    "..kkkk..",
    ".kuuuuk.",
    "kuuuuuuk",
    "uussssuu",
    "kskssksk",
    ".kssssk.",
)
IVY: Rows = (*IVY_HEAD, ".kmmmmk.", "kmmmmmmk", "kmmmmmmk", ".kskksk.", ".kk..kk.")
IVY_STEP: Rows = (*IVY_HEAD, ".kmmmmk.", "kmmmmmmk", "kmmmmmmk", "kskk.ksk", "kk....kk")
IVY_REACH: Rows = (
    "......ks",
    "......ks",
    "..kkkkks",
    ".kuuuuks",
    "kuuuuuuk",
    "uussssuu",
    "kskssksk",
    ".kssssk.",
    ".kmmmmk.",
    "kmmmmmmk",
    "kmmmmmmk",
    ".kskksk.",
    ".kk..kk.",
)
STORY_ARTS: tuple[tuple[str, Rows], ...] = (
    ("Tam knock", TAM_KNOCK),
    ("Ivy", IVY),
    ("Ivy step", IVY_STEP),
    ("Ivy reach", IVY_REACH),
)
