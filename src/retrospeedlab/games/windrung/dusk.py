import pyxel

from retrospeedlab.games.shared.cutscene import Shot
from retrospeedlab.games.windrung.aloft import spiral
from retrospeedlab.games.windrung.cast import HERO, balloon
from retrospeedlab.games.windrung.palette import GOLD, NIGHT, PEACH, SLATE, STRAW
from retrospeedlab.games.windrung.station import sea

HORIZON = 150
SUN_X, SUN_TOP, SINK_EVERY = 52, 118, 5
STORM_SHIFT = 78
GLOW_BANDS = ((0, SLATE), (40, NIGHT), (70, SLATE), (100, PEACH))


def dusk(clock: int) -> None:
    for top, color in GLOW_BANDS:
        pyxel.rect(0, top, pyxel.width, HORIZON - top, color)
    pyxel.circ(SUN_X, SUN_TOP + clock // SINK_EVERY, 16, GOLD)
    pyxel.circ(SUN_X, SUN_TOP + clock // SINK_EVERY, 11, STRAW)
    pyxel.camera(-STORM_SHIFT, 0)
    spiral(clock, 18)
    pyxel.camera()
    sea(HORIZON, clock)
    bob = round(pyxel.sin(clock * 5) * 3)
    balloon(70 + clock // 2, 136 + bob, HERO, clock, clock % 40 < 16)


DUSK_SHOT = Shot(
    180,
    dusk,
    (),
    ("BRISA PROMISED: THERE BEFORE DARK.", "THE SUN SETS IN FIVE MINUTES."),
    "T90 Q100 @0 V48 O4 L4 G E C2",
)
