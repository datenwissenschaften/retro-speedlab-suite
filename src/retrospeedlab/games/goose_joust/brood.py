Rows = tuple[str, ...]

MABEL_HEAD: Rows = (
    "................",
    "................",
    ".............kk.",
    "............kwwk",
    "...........kwwkk",
    "...........kwwoo",
    "...........kwwkk",
    "...........kwwk.",
    "...........kwwk.",
)
MABEL_BODY: Rows = (
    "...kkkkkk.kwwk..",
    ".kkwwmmwwkwwwk..",
    ".kwwwwmmwwwwwk..",
    "..kwwwwwwwwwk...",
    "...kkkmmmkkk....",
)
MABEL_STAND: Rows = (*MABEL_HEAD, *MABEL_BODY, "......ok.ok.....", ".....ooo.ooo....")
MABEL_WALK: Rows = (*MABEL_HEAD, *MABEL_BODY, ".....ok...ok....", "....ooo..ooo....")
MABEL_HONK: Rows = (
    *MABEL_HEAD[:4],
    "...........kwwko",
    "...........kwwk.",
    "...........kwwko",
    *MABEL_HEAD[7:],
    *MABEL_BODY,
    "......ok.ok.....",
    ".....ooo.ooo....",
)
MABEL_FLAP: Rows = (
    "..kk............",
    ".kmmk...........",
    ".kmwmk.......kk.",
    "..kmwmk.....kwwk",
    "..kmwwmk...kwwkk",
    "...kmwwmk..kwwoo",
    "....kmwwk..kwwkk",
    ".....kmwk..kwwk.",
    "......kk...kwwk.",
    *MABEL_BODY,
    ".....ok..ok.....",
    "....oo....oo....",
)
GOSLING: Rows = ("........", "....kk..", "...kyyk.", "...kyko.", "kk.kyyk.", "kyykyyk.", ".kyyyyk.", "..kkkk..")
GOSLING_PEEP: Rows = ("........", "....kk.o", "...kyykk", "...kyk..", "kk.kyykk", "kyykyyko", ".kyyyyk.", "..kkkk..")
GOSLING_HOP: Rows = ("....kk..", "...kyyk.", "...kyko.", "kk.kyyk.", "kyykyyk.", ".kyyyyk.", "..kkkk..", "..o..o..")
LILY_PAD: Rows = (
    "................",
    "....kkkk.kkk....",
    "..kkggggkgggkk..",
    ".kggggggkgggggk.",
    "kgggdggggggdgggk",
    "kggggdggggdggggk",
    ".kggggdgggdgggk.",
    "..kkggggggggkk..",
    "....kkkkkkkk....",
)
NOTE: Rows = ("...kk...", "...kyk..", "...kyyk.", "...ky.k.", ".kkky...", "kyyyk...", "kyyk....", ".kk.....")
HEART: Rows = ("........", ".kk.kk..", "krrkrrk.", "krrrrrk.", ".krrrk..", "..krk...", "...k....", "........")
