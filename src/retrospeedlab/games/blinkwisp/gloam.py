ROAM, SEEK, FEED = range(3)
MAX_HP = 16
PHASE_TWO_HP = 8
HALF_WIDTH, HALF_HEIGHT = 12, 10
FEED_LIFT = 10
HOME = (128, 40)
SINE = (
    0,
    12,
    24,
    35,
    45,
    53,
    59,
    63,
    64,
    63,
    59,
    53,
    45,
    35,
    24,
    12,
    0,
    -12,
    -24,
    -35,
    -45,
    -53,
    -59,
    -63,
    -64,
    -63,
    -59,
    -53,
    -45,
    -35,
    -24,
    -12,
)
CENTER_X, CENTER_Y = 128, 92
REACH_X, REACH_Y = 72, 44
SCALE = 64
PATH_SLOWNESS = 6
FEED_FRAMES = (120, 80)
ROAM_SPEED = (16, 26)
SEEK_SPEED = (26, 34)
SPAWN_FRAMES = (240, 200)
MOTH_LIMIT = (2, 4)
HIT_SHIELD = 24
ARRIVED = 2


def phase(hp: int) -> int:
    return int(hp <= PHASE_TWO_HP)


def roam_point(step: int) -> tuple[int, int]:
    index = step // PATH_SLOWNESS
    x = CENTER_X + REACH_X * SINE[index % len(SINE)] // SCALE
    y = CENTER_Y + REACH_Y * SINE[(index * 2 + len(SINE) // 4) % len(SINE)] // SCALE
    return x, y
