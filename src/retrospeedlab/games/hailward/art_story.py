from retrospeedlab.games.hailward.art import Rows

MAUD_HEAD: Rows = (
    "...aaaa...",
    "..aaaaaa..",
    ".aaaaaaaa.",
    "..mllllm..",
    "..mlklkm..",
    "..mllllm..",
    "...llll...",
)
MAUD_LEGS: Rows = (
    "..dddddd..",
    "..dd..dd..",
    "..tt..tt..",
    ".ttt..ttt.",
)
MAUD: Rows = (
    *MAUD_HEAD,
    "..ssssss..",
    ".ssssssss.",
    ".ssssssss.",
    ".lssssssl.",
    "..ssssss..",
    *MAUD_LEGS,
)
MAUD_POLISH: Rows = (
    *MAUD_HEAD,
    "..sssssslw",
    ".sssssss.w",
    ".ssssssss.",
    ".lssssss..",
    "..ssssss..",
    *MAUD_LEGS,
)
MAUD_WAVE: Rows = (
    "...aaaa..l",
    "..aaaaaa.s",
    ".aaaaaaaas",
    "..mllllm.s",
    "..mlklkm.s",
    "..mllllm.s",
    "...llll..s",
    "..ssssssss",
    ".ssssssss.",
    ".ssssssss.",
    ".lssssss..",
    "..ssssss..",
    *MAUD_LEGS,
)
MEG_TOP: Rows = (
    "...eeee...",
    "..eeeeee..",
    "..elllle..",
    "..elklke.e",
    "..ellllee.",
    "...llll...",
    "..aaaaaa..",
    ".aaaaaaaa.",
    ".aaaakaaa.",
    ".aaaaaaaa.",
    ".laaaaaal.",
    "..aaaaaa..",
)
MEG: Rows = (
    *MEG_TOP,
    "..pppppp..",
    "..pp..pp..",
    "..kk..kk..",
    ".kkk..kkk.",
)
MEG_STEP: Rows = (
    *MEG_TOP,
    "..pppppp..",
    ".pp....pp.",
    ".kk....kk.",
    "kkk....kkk",
)
HERRING: Rows = (
    "....mmmm....",
    "..mwwwwwmm.m",
    ".kwwwwwwwwmm",
    "..mmiiiimm.m",
    "....mmmm....",
)
