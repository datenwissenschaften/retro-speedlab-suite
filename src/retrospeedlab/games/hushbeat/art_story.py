from retrospeedlab.games.hushbeat.art_cast import swap

TIN_BIRD = (
    "......kk......",
    ".....kyyk.....",
    "....kyykyk....",
    ".kk.kyyyyokk..",
    "kfk.kyyyyyk...",
    ".kffkyoooyyk..",
    ".kk.kyyoooyk..",
    "....kkyyykk...",
    ".....k...k....",
)
TIN_BIRD_SING = swap(TIN_BIRD, 2, ("....kyykyokk..", ".kk.kyyyyk....", "kfk.kyyyyyokk."))
AMARO = (
    "....kkkkk.......",
    "...kbbbbbk......",
    "..kbbbbbbbk.....",
    "..kbbwwwwwbk....",
    "..kbwkwwkwwk....",
    "..kbwwwwwwwk....",
    "..kbpwwwwpwk....",
    "...kwwrrwwk.....",
    "....kkwwwk......",
    "...kttkwkttk....",
    "..kttttttttk....",
    "..kttcccccccck..",
    "..ktcwwwwwccck..",
    "..ktcwkwwkwcck..",
    "..ktcwwppwwcck..",
    "..kttcwwwwccttk.",
    "..ktttcccccttttk",
    "..kttttttttttttk",
    "..ktttttttttttk.",
    "...kkkkkkkkkkk..",
    "....kw....kw....",
    "....kk....kk....",
)
LEO_CRYING = ("..ktckkwwkkcck..", "..ktcwrrrrwcck..")
LEO_ASLEEP = ("..ktcwswwswcck..",)
AMARO_SAD = swap(AMARO, 7, ("...kwwkkwwk.....",))
AMARO_CRY = swap(AMARO_SAD, 13, LEO_CRYING)
AMARO_YAWN = swap(swap(AMARO_CRY, 4, ("..kbwswwswwk....",)), 7, ("...kwrrrrwk.....", "....kkrrwk......"))
AMARO_JOY = swap(AMARO, 13, LEO_ASLEEP)
PIE = (
    "....kkkk....",
    "..kkookokk..",
    ".koyoyyoyok.",
    "kooooooooook",
    "kbbbbbbbbbbk",
    ".kbbbbbbbbk.",
    "..kkkkkkkk..",
)
STORY_ART = (
    ("Tin bird", TIN_BIRD),
    ("Tin bird sing", TIN_BIRD_SING),
    ("Amaro", AMARO),
    ("Amaro sad", AMARO_SAD),
    ("Amaro cry", AMARO_CRY),
    ("Amaro yawn", AMARO_YAWN),
    ("Amaro joy", AMARO_JOY),
    ("Pie", PIE),
)
