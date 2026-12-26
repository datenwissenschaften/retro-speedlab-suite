HAIR = (
    "......k.k.......",
    ".....kbkbkk.....",
    "....kbbbbbbk....",
    "...kbbbbbbbbk...",
    "..kbbbbbbbbbbk..",
    "..kbbwwbbwwbbk..",
    "..kbwwwwwwwwbk..",
)
OPEN = (
    "..kwwkwwwwkwwk..",
    "..kwwkwwwwkwwk..",
)
LOOK = (
    "..kwwwkwwwwkwk..",
    "..kwwwkwwwwkwk..",
)
WIDE = (
    "..kwkkwwwwkkwk..",
    "..kwkkwwwwkkwk..",
)
SLEEPY = (
    "..kwwwwwwwwwwk..",
    "..kwwkwwwwkwwk..",
)
CLOSED = (
    "..kwwwwwwwwwwk..",
    "..kwkkkwwkkkwk..",
)
SMILE = (
    "..kiwwwwwwwwik..",
    "...kwwkwwkwwk...",
    "....kwwkkwwk....",
    ".....kkkkkk.....",
)
FLAT = (
    "..kiwwwwwwwwik..",
    "...kwwwwwwwwk...",
    "....kwkkkkwk....",
    ".....kkkkkk.....",
)
GASP = (
    "..kiwwwkkwwwik..",
    "...kwwkrrkwwk...",
    "....kwwkkwwk....",
    ".....kkkkkk.....",
)
COLLAR = (
    "......kttk......",
    "....kkttttkk....",
    "...kttcttcttk...",
)
HEAD_FRAMES = (
    HAIR + OPEN + FLAT + COLLAR,
    HAIR + LOOK + FLAT + COLLAR,
    HAIR + WIDE + GASP + COLLAR,
    HAIR + SLEEPY + SMILE + COLLAR,
    HAIR + CLOSED + SMILE + COLLAR,
    HAIR + SLEEPY + GASP + COLLAR,
    HAIR + OPEN + SMILE + COLLAR,
)
BODY_TOP = (
    "................",
    "......k.k.......",
    ".....kbkbkk.....",
    "....kbbbbbbk....",
    "...kbbwbbwbbk...",
)
FACE = (
    "...kbwwwwwwbk...",
    "...kwkwwwwkwk...",
    "...kiwwwwwwik...",
    "....kwwkkwwk....",
    ".....kkkkkk.....",
    "....ktcttctk....",
    "...kwttttttwk...",
)
FACE_WAVE = (
    "...kbwwwwwwbkkk.",
    "...kwkwwwwkwkwk.",
    "...kiwwwwwwikwk.",
    "....kwwkkwwk.kt.",
    ".....kkkkkk.kt..",
    "....ktcttctkkt..",
    "...kwtttttttk...",
)
LEGS = (
    "....kcttttck....",
    "....kttkkttk....",
    "....kwwk.kwwk...",
    "....kkk...kkk...",
)
BODY_FRAMES = (BODY_TOP + FACE + LEGS, BODY_TOP + FACE_WAVE + LEGS)
