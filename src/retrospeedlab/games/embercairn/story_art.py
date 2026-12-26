SOL_CAP = (
    "......kkkk......",
    ".....kddddk.....",
    "....kddddddk....",
    "...kkkkkkkkkk...",
    "....kwwwwwwk....",
)
SOL_EYES = "....kwkwwkwk...."
SOL_SHUT = "....kkwwwkkk...."
SOL_GLAD = "....kokwwkok...."
SOL_BEARD = (
    "....kwwwcwwk....",
    "...kmmwwwwmmk...",
    "...kmmmmmmmmk...",
    "....kmmmmmmk....",
)
SOL_STRIDE = ("...kssk.kssk....", "...kkk..kkk.....")
SOL_STEP = ("....kssksk......", "....kkkkkk......")


def sol_coat(hands: str) -> tuple[str, ...]:
    return (
        "...kssmmmmssk...",
        "..ksssskksssk...",
        f"..k{hands}ssssss{hands}k..",
        "...ksssssssk....",
    )


SOL_REACH = (
    "...kssmmmmssk...",
    "..ksssskksssskkk",
    "..ksssssssssswwk",
    "...ksssssssk.kk.",
)
SOL_FRAMES = (
    SOL_CAP + (SOL_EYES,) + SOL_BEARD + sol_coat("ww") + SOL_STRIDE,
    SOL_CAP + (SOL_EYES,) + SOL_BEARD + sol_coat("ww") + SOL_STEP,
    SOL_CAP + (SOL_SHUT,) + SOL_BEARD + sol_coat("tt") + SOL_STRIDE,
    SOL_CAP + (SOL_SHUT,) + SOL_BEARD + sol_coat("tt") + SOL_STEP,
    SOL_CAP + (SOL_GLAD,) + SOL_BEARD + sol_coat("ww") + SOL_STRIDE,
    SOL_CAP + (SOL_GLAD,) + SOL_BEARD + SOL_REACH + SOL_STRIDE,
)
WICK_PLAY = (
    "............yy..",
    "...........yooy.",
    "............oo..",
    ".....kkkkk...u..",
    "....kccccck..u..",
    "...kcccccccckuk.",
    "...kcccccwwwkuk.",
    "...kcccccwkwkuk.",
    "...kccccwwwwkck.",
    "....kcccwwwkccck",
    "...kuccccccwwcck",
    "..kuuccccccuukk.",
    "..kuccccccccuk..",
    "..kucccuucccuk..",
    "...kkuukkuukk...",
    "....kkk..kkk....",
)
WICK_KNEEL = (
    "................",
    "................",
    "................",
    "...........yy...",
    "..........yooy..",
    "....kkkkk..oo...",
    "...kcccccck.u...",
    "..kcccccccckuk..",
    "..kccwwwwcckuk..",
    "..kcwkwwkwckuk..",
    "..kcwwwwwwckuk..",
    "..kucccccccuuk..",
    ".kuucccccccuuk..",
    ".kucwwccwwcuk...",
    ".kkuukkkkuukkk..",
    "..kkkk..kkkk....",
)
OCARINA = ("........", "...kk...", "..kcck..", ".kcccckk", "kckckcck", "kcccccck", ".kccccck", "..kkkkk.")
BOWL = ("........", "........", ".kkkkkk.", "kwwywwwk", "kcccccck", ".kcccck.", "..kkkk..", "........")
NOTE = ("...kk...", "...kyk..", "...kyyk.", "...ky.k.", ".kkky...", "kyyyk...", "kyyk....", ".kk.....")
HEART = ("........", ".kk.kk..", "korkrrk.", "korrrrk.", "krrrrrk.", ".krrrk..", "..krk...", "...k....")
CAST = (
    ("Sol walk 1", SOL_FRAMES[0]),
    ("Sol walk 2", SOL_FRAMES[1]),
    ("Sol cold 1", SOL_FRAMES[2]),
    ("Sol cold 2", SOL_FRAMES[3]),
    ("Sol glad", SOL_FRAMES[4]),
    ("Sol serve", SOL_FRAMES[5]),
    ("Wick play", WICK_PLAY),
    ("Wick kneel", WICK_KNEEL),
)
PROPS = (("Ocarina", OCARINA), ("Bowl", BOWL), ("Note", NOTE), ("Heart", HEART))
