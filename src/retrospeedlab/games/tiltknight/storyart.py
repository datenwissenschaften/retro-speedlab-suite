from retrospeedlab.games.tiltknight.art import TATU, Rows


def with_rows(base: Rows, changes: dict[int, str]) -> Rows:
    return tuple(changes.get(index, row) for index, row in enumerate(base))


TATU_STEP = with_rows(TATU, {12: "....tt...tt...m.", 13: "....tt...tt.....", 14: "...kkk..kkk....."})
TATU_LUTE = with_rows(
    TATU,
    {
        2: "......mmmmm.....",
        3: ".....mmwmmmm..gg",
        4: ".....mnnnnmm..b.",
        5: ".....mmmmmmm.b..",
        6: "......mttmm.b...",
        7: "...kkkkkkkkt....",
        8: "..kgggkttkbk....",
        9: ".kggggggtbtktk..",
        10: ".kggnnggbttkttk.",
        11: ".kaggggattktk...",
        12: "...aaaa...tt....",
        13: "...tt.....tt....",
    },
)
TATU_STRUM = with_rows(TATU_LUTE, {11: ".kaggggakktk....", 12: "...aaaatt.tt...."})
TATU_BALL: Rows = (
    "....kkkk....",
    "..kkttttkk..",
    ".kttkttkttk.",
    ".kttkttkttk.",
    "kttkttkttkmk",
    "kttkttkttmmr",
    "kttkttkttmnk",
    "kttkttkttkmk",
    ".kttkttkttk.",
    ".kttkttkttk.",
    "..kkttttkk..",
    "....kkkk....",
)
CRUST: Rows = (
    "..kkkk..",
    ".kttttk.",
    "kttgttgk",
    "kkttttkk",
    ".kkkkkk.",
)
LOAF: Rows = (
    "...kkkk...",
    ".kkgtkgtk.",
    "kgtkgtkgtk",
    "kttttttttk",
    "kbbbbbbbbk",
    ".kkkkkkkk.",
)
NOTE: Rows = (
    "..ww.",
    "..w.w",
    "..w..",
    "..w..",
    "www..",
    "www..",
    ".w...",
)
HEART: Rows = (
    ".rr.rr.",
    "rwrrrrr",
    "rrrrrrr",
    ".rrrrr.",
    "..rrr..",
    "...r...",
)
PUDDICK: Rows = (
    ".....wwwwww.....",
    "....wwwwwwww....",
    "....wmwwwwmw....",
    "....kkttttkk....",
    "....ktwttwtk....",
    ".....tnttnt.....",
    ".....rkttkr.....",
    "......tkkt......",
    ".......tt.......",
    "....uuuuuuuu....",
    "...uuwwwwwwuu...",
    "..uuwwwwwwwwuu..",
    ".tuuwwwwwwwwuut.",
    ".tuuwwwwwwwwuut.",
    ".t.uwwwwwwwwu.t.",
    "...uwwwwwwwwu...",
    "..uuwwwwwwwwuu..",
    "..uuuwwwwwwuuu..",
    "...uuuuuuuuuu...",
    ".....kk..kk.....",
    "....kkk..kkk....",
)
CLOSED_EYES = {4: "....kttttttk....", 5: ".....kkttkk....."}
PUDDICK_KNEAD = with_rows(
    PUDDICK,
    {
        12: "..uuwwwwwwwwuu..",
        13: ".uuuwwwwwwwwuuu.",
        14: "..tuwwwwwwwwut..",
        15: "...ttwwwwwwtt...",
    },
)
PUDDICK_YAWN = with_rows(PUDDICK, {**CLOSED_EYES, 6: ".....rtnntr.....", 7: "......tnnt......"})
PUDDICK_DOZE = with_rows(PUDDICK, {**CLOSED_EYES, 6: ".....rttttr.....", 7: "......tkkt......"})
PUDDICK_WAVE = with_rows(
    PUDDICK,
    {
        5: ".....tnttnt..t..",
        6: ".....rkttkr..t..",
        7: "......tkkt...t..",
        8: ".......tt...uu..",
        9: "....uuuuuuuuu...",
        12: ".tuuwwwwwwwwuu..",
        13: ".tuuwwwwwwwwuu..",
        14: ".t.uwwwwwwwwu...",
    },
)
PUDDICK_AWAKE = with_rows(PUDDICK, {4: "....kwwttwwk....", 5: ".....wnttnw....."})
