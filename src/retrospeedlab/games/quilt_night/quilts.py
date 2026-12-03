from retrospeedlab.games.quilt_night.codes import (
    BOBBIN,
    CATHEDRAL_WINDOW,
    DRUNKARDS_PATH,
    FLYING_GEESE,
    LEFT,
    LEFT_HAND,
    LOG_CABIN,
    LONE_STAR,
    MOTH,
    NINE_PATCH,
    QUEEN,
    RIGHT,
    RIGHT_HAND,
    SNARL,
    WEDDING_RING,
)
from retrospeedlab.games.quilt_night.quilt import Flier, Pane, Quilt, Snip

TOP_LEFT = Snip(0, 0, LEFT_HAND, RIGHT)
TOP_RIGHT = Snip(60, 0, RIGHT_HAND, LEFT)
NINE_PINS = tuple((column, row) for row in (12, 24, 36) for column in (15, 30, 45))

LOG_CABIN_QUILT = Quilt(
    "LOG CABIN",
    "ONE MOTH, ONE HEARTH",
    LOG_CABIN,
    75,
    20,
    (Flier(MOTH, 120, 64, 3, 10),),
    (),
    1,
    (),
    (),
)
FLYING_GEESE_QUILT = Quilt(
    "FLYING GEESE",
    "SNIPS PACE THE SEAMS",
    FLYING_GEESE,
    78,
    22,
    (Flier(MOTH, 96, 72, 5, 12),),
    (TOP_LEFT, TOP_RIGHT),
    1,
    (),
    (),
)
NINE_PATCH_QUILT = Quilt(
    "NINE PATCH",
    "NINE PINS, TWO MOTHS",
    NINE_PATCH,
    78,
    22,
    (Flier(MOTH, 64, 56, 3, 11), Flier(MOTH, 176, 100, 11, 11)),
    (),
    1,
    NINE_PINS,
    (),
)
DRUNKARDS_PATH_QUILT = Quilt(
    "DRUNKARD'S PATH",
    "THE BOBBIN GOT LOOSE",
    DRUNKARDS_PATH,
    80,
    24,
    (Flier(BOBBIN, 120, 60, 2, 22), Flier(MOTH, 60, 100, 13, 11)),
    (TOP_LEFT,),
    1,
    (),
    (),
)
CATHEDRAL_WINDOW_QUILT = Quilt(
    "CATHEDRAL WINDOW",
    "A SNIP ON EVERY PANE",
    CATHEDRAL_WINDOW,
    82,
    24,
    (Flier(MOTH, 120, 44, 5, 12),),
    (Snip(10, 8, LEFT_HAND, RIGHT), Snip(50, 34, RIGHT_HAND, LEFT), TOP_RIGHT),
    1,
    (),
    (Pane(10, 8, 8, 6), Pane(42, 8, 8, 6), Pane(10, 28, 8, 6), Pane(42, 28, 8, 6), Pane(26, 18, 8, 8)),
)
WEDDING_RING_QUILT = Quilt(
    "WEDDING RING",
    "A LOOSE THREAD GOES ROUND",
    WEDDING_RING,
    85,
    26,
    (Flier(SNARL, 120, 80, 0, 13), Flier(MOTH, 60, 50, 6, 12)),
    (TOP_LEFT, TOP_RIGHT),
    1,
    (),
    (),
)
LONE_STAR_QUILT = Quilt(
    "LONE STAR",
    "THE MOTH QUEEN WAKES",
    LONE_STAR,
    86,
    26,
    (Flier(QUEEN, 120, 72, 4, 11),),
    (TOP_LEFT, TOP_RIGHT),
    1,
    (),
    (),
)

CAMPAIGN = (
    LOG_CABIN_QUILT,
    FLYING_GEESE_QUILT,
    NINE_PATCH_QUILT,
    DRUNKARDS_PATH_QUILT,
    CATHEDRAL_WINDOW_QUILT,
    WEDDING_RING_QUILT,
    LONE_STAR_QUILT,
)
QUILT_NAMES = tuple(quilt.name for quilt in CAMPAIGN)
LAST_QUILT = len(CAMPAIGN) - 1
