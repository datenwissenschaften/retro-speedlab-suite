import pyxel

from retrospeedlab.games.quilt_night.cast import (
    CHAIR_X,
    HERO,
    LAB_INK,
    LAP_Y,
    PROP,
    blit,
    gran,
    heart,
    mum,
    pincushion,
    zeds,
)
from retrospeedlab.games.quilt_night.codes import PATTERNS
from retrospeedlab.games.quilt_night.palette import CREAM, GOLD, NIGHT, OCHRE, PLUM, ROSE, SAGE, SKY, TEAL, WOOD
from retrospeedlab.games.quilt_night.sampler import bare, sampler
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    draw_bricks,
    draw_lab_room,
)

ROOM = 16
LAP_SCALE = 0.2
TABLE = (48, 140, 30)
SHELVES = (84, 122, 160)
FOLDS = (ROSE, SAGE, SKY, GOLD, TEAL, OCHRE, PLUM)
FOLD_EVERY, PER_SHELF = 8, 5
MOTH_PATHS = ((54, 70), (66, 90), (46, 84))
MOTHS_FROM = 50
DOOR_OPENS, HANDS_OVER, GRAN_LAUGHS = 20, 110, 120
HEART_EVERY, HEART_RISE = 20, 40
MUM_WALK = Move(
    ("Gran awake",), 8, (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (CHAIR_X + 30, FLOOR_Y), 30, 90, 0, False, HERO
)


def side_table(clock: int) -> None:
    x, top, width = TABLE
    pyxel.rect(x, top, width, 4, WOOD)
    pyxel.rect(x + 3, top + 4, 3, FLOOR_Y - top - 4, WOOD)
    pyxel.rect(x + width - 6, top + 4, 3, FLOOR_Y - top - 4, WOOD)
    pincushion(x + width // 2, top - 6, 7)
    blit("Bodkin", x + width // 2 + 3, top - 4, clock // 40 % 2 == 1, PROP)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    side_table(clock)
    rock = gran("Gran asleep", CHAIR_X, clock, HERO)
    sampler(CHAIR_X + rock, LAP_Y, LAP_SCALE, 0, clock)
    zeds(CHAIR_X + 12, FLOOR_Y - 40, clock)


def shelf(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_bricks(LAB_INK, 0, 26, pyxel.width, FLOOR_Y)
    pyxel.rect(0, FLOOR_Y, pyxel.width, 32, WOOD)
    for row, y in enumerate(SHELVES):
        pyxel.rect(24, y, 150, 4, WOOD)
        for place in range(PER_SHELF):
            fold = row * PER_SHELF + place
            if clock >= 10 + fold * FOLD_EVERY:
                color = FOLDS[fold % len(FOLDS)]
                pyxel.rect(30 + place * 28, y - 12, 24, 12, color)
                pyxel.line(30 + place * 28, y - 6, 53 + place * 28, y - 6, CREAM)
    gran("Gran asleep", 212, clock, HERO)
    zeds(224, FLOOR_Y - 40, clock)


def moths(clock: int) -> None:
    room(clock)
    pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    queen = "Queen open" if clock // 6 % 2 else "Queen shut"
    blit(queen, WINDOW_X + WINDOW_WIDTH // 2 + round(pyxel.sin(clock * 2) * 12), WINDOW_Y + 40, False, HERO)
    pyxel.clip()
    for moth, (x, y) in enumerate(MOTH_PATHS):
        since = max(0, clock - MOTHS_FROM - moth * 20)
        spot = (x + since * (CHAIR_X - x) // 140, y + since * (LAP_Y - y) // 140 + round(pyxel.sin(since * 9) * 6))
        if clock >= MOTHS_FROM + moth * 20:
            blit("Moth open" if (clock // 4 + moth) % 2 else "Moth shut", *spot, False, PROP)


def dreaming(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.dither(0.5)
    pyxel.rect(0, 0, pyxel.width, FLOOR_Y, NIGHT)
    pyxel.dither(1.0)
    gran("Gran frown", CHAIR_X, clock // 3, HERO)
    for step, radius in enumerate((2, 3, 4)):
        pyxel.circ(CHAIR_X + 14 + step * 8, FLOOR_Y - 46 - step * 9, radius, CREAM)
    pyxel.elli(CHAIR_X + 24, 60, 60, 40, CREAM)
    bare(CHAIR_X + 54, 80, 22, GOLD if clock // 16 % 2 else ROSE)


def arrival(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    if clock >= DOOR_OPENS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, NIGHT)
    side_table(clock)
    rock = gran("Gran laugh" if clock >= GRAN_LAUGHS else "Gran awake", CHAIR_X, clock, HERO)
    sampler(CHAIR_X + rock, LAP_Y, LAP_SCALE, PATTERNS, clock)
    if clock < MUM_WALK.begin:
        return
    x, y = MUM_WALK.place(clock)
    mum(x, y, HERO)
    held = (CHAIR_X + rock, LAP_Y - 6) if clock >= HANDS_OVER else (x - 10, y - 20)
    blit("Clem", *held, False, PROP)
    for count in range(max(0, clock - GRAN_LAUGHS + HEART_EVERY) // HEART_EVERY):
        rise = clock - GRAN_LAUGHS - count * HEART_EVERY
        if 0 <= rise < HEART_RISE:
            heart(CHAIR_X - 8 + count % 3 * 8, LAP_Y - 30 - rise, ROSE)
