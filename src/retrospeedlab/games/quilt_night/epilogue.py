import pyxel

from retrospeedlab.games.quilt_night.cast import HERO, LAB_INK, PROP, blit
from retrospeedlab.games.quilt_night.codes import PATTERNS
from retrospeedlab.games.quilt_night.draw import label
from retrospeedlab.games.quilt_night.keepsakes import stars
from retrospeedlab.games.quilt_night.palette import CREAM, DUSK, GOLD, MOON, NIGHT, PLUM, ROSE
from retrospeedlab.games.quilt_night.sampler import sampler
from retrospeedlab.games.quilt_night.sewing import ROOM
from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import draw_lab_front, front_window

SEW_EVERY = 12
SAMPLER_SPOT = (128, 112)
DAWN_BANDS = ((150, DUSK), (164, PLUM), (174, ROSE))
STAR_SEWN = PATTERNS * SEW_EVERY
FLY_OFF = STAR_SEWN + 6
QUEEN_OFF = Move(("Queen open", "Queen shut"), 6, (150, 96), (290, 30), FLY_OFF, 160, 20, True, HERO)
MOTHS_OFF = tuple(
    Move(
        ("Moth open", "Moth shut"),
        4,
        (96 + moth * 24, 130),
        (270 + moth * 10, 40 + moth * 20),
        FLY_OFF,
        150,
        10,
        True,
        PROP,
    )
    for moth in range(4)
)
LIGHT_ON = 60
ZEDS, ZED_RISE = 3, 24


def sewn(clock: int) -> None:
    pyxel.cls(NIGHT)
    stars(clock)
    for top, color in DAWN_BANDS:
        pyxel.rect(0, top, pyxel.width, 180 - top, color)
    sampler(*SAMPLER_SPOT, 1.0, min(PATTERNS, clock // SEW_EVERY + 1), clock)
    if clock >= STAR_SEWN:
        for ray in range(8):
            reach = 20 + (clock - STAR_SEWN) % 24
            angle = ray * 45 + clock * 2
            x, y = SAMPLER_SPOT[0] + pyxel.cos(angle) * reach, SAMPLER_SPOT[1] + pyxel.sin(angle) * reach
            pyxel.pset(x, y, GOLD if ray % 2 else CREAM)
    for move in (QUEEN_OFF, *MOTHS_OFF):
        if clock < move.finish:
            x, y = move.place(clock)
            blit(move.name(clock), x, y, move.flip, move.scale)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    x, y = front_window(ROOM)
    for count in range(ZEDS if clock >= LIGHT_ON else 0):
        rise = (clock - LIGHT_ON + count * ZED_RISE // ZEDS) % ZED_RISE
        label(x + 6 + rise // 3, y + 4 - rise, "Z", MOON, 1)


HOMECOMING = Shot(
    180,
    home,
    (),
    ("THE NIGHT SHIFT IS OVER.", "BODKIN NAPS IN THE PINCUSHION."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 E",
)
