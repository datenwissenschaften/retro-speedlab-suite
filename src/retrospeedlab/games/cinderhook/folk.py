from retrospeedlab.games.cinderhook.art import FLICK_AIR, FLICK_STAND, Rows

FLICK_DOZE: Rows = (*FLICK_STAND[:4], "..krkkrkkk..", *FLICK_STAND[5:])
FLICK_RAISE: Rows = (
    *FLICK_STAND[:8],
    *FLICK_AIR[8:12],
    "....knbk....",
    "....knbk....",
    "...kn..bk...",
    "...kn..bk...",
    "..kkn..bkk..",
    "..kkk..kkk..",
)
ARLO_HAIR: Rows = (
    "...kkkkkk...",
    "..kbbbbbbk..",
    ".kbbbbbbbbk.",
    ".kbnnnnnnbk.",
    ".knnknnknnk.",
)
ARLO_SAD_MOUTH: Rows = (
    ".knnnnnnnnk.",
    "..knnbbnnk..",
    "....kkkk....",
)
ARLO_GLAD_MOUTH: Rows = (
    ".knprnnrpnk.",
    "..knnrrnnk..",
    "....kkkk....",
)
ARMS_DOWN: Rows = (
    "....gggg....",
    "...kggggk...",
    "..kssggssk..",
    ".kfkssssksk.",
    ".kf.kssk.sk.",
    "....kssk....",
)
ARMS_UP: Rows = (
    ".kf.gggg.sk.",
    "..kfggggsk..",
    "..kssggssk..",
    "...kssssk...",
    "....kssk....",
    "....kssk....",
)
LEGS_STAND: Rows = (
    "...kd..dk...",
    "...kd..dk...",
    "..kkd..dkk..",
    "..kkk..kkk..",
)
LEGS_STEP: Rows = (
    "..kd....dk..",
    ".kd......dk.",
    ".kd......dk.",
    "kkk......kkk",
)
ROCKET: Rows = (
    "..r..",
    ".rrr.",
    ".ggg.",
    ".gwg.",
    ".ggg.",
    ".yyy.",
    ".ggg.",
    ".ggg.",
    "rgggr",
    "r.n.r",
    "..n..",
    "..n..",
    "..n..",
    "..n..",
)
STORY_NAMES = ("Flick doze", "Flick raise", "Arlo", "Arlo step", "Arlo glad", "Arlo cheer", "Arlo run", "Rocket")
STORY_FRAMES: tuple[Rows, ...] = (
    FLICK_DOZE,
    FLICK_RAISE,
    ARLO_HAIR + ARLO_SAD_MOUTH + ARMS_DOWN + LEGS_STAND,
    ARLO_HAIR + ARLO_SAD_MOUTH + ARMS_DOWN + LEGS_STEP,
    ARLO_HAIR + ARLO_GLAD_MOUTH + ARMS_DOWN + LEGS_STAND,
    ARLO_HAIR + ARLO_GLAD_MOUTH + ARMS_UP + LEGS_STAND,
    ARLO_HAIR + ARLO_GLAD_MOUTH + ARMS_DOWN + LEGS_STEP,
    ROCKET,
)
