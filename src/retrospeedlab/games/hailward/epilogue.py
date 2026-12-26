import pyxel

from retrospeedlab.games.hailward.cast import HERO, PROP, blit, horn_notes
from retrospeedlab.games.hailward.crownview import BODY, draw_body, draw_eyes
from retrospeedlab.games.hailward.harbour import HORN_FROM, NOTE_EVERY, gallery, open_sea, smack
from retrospeedlab.games.hailward.palette import AMBER, FOAM, ICE, INK, LAMP, MIST, NIGHT, SLATE, STORM
from retrospeedlab.games.hailward.props import draw_fog
from retrospeedlab.games.hailward.scene import draw_backdrop, draw_light, draw_shore, draw_weather
from retrospeedlab.games.hailward.tuning import CROWN_Y, HORIZON
from retrospeedlab.games.hailward.waves import CROWN_ROCK, MURK
from retrospeedlab.games.shared.cutscene import Move, Shot

ALL_LIT = 0xFF
DROP = 26
CROWN_SPOT = 176
CRACKS, BREAKS = 24, 60
STORM_WIND = 12
DAWN_BANDS = ((HORIZON - 18, AMBER), (HORIZON - 8, LAMP))
FLEET = 11
DOCK_X, DOCK_Y, DOCK_GAP = 116, 150, 11
COUNT_FROM, COUNT_EVERY = 20, 9
EMPTY_X = DOCK_X + FLEET * DOCK_GAP
FOG_BOAT = Move(("Smack",), 8, (300, 172), (170, 172), 96, 230, 0, False, HERO)
FIND_AIM, LOST_AIM = 220, 120


def breaking(clock: int) -> None:
    gone = max(0, clock - BREAKS)
    draw_backdrop(CROWN_ROCK, clock * (1 + gone // 10), STORM_WIND if gone else 0)
    pyxel.dither(min(1.0, gone / 80))
    for top, color in DAWN_BANDS:
        pyxel.rect(0, top, pyxel.width, HORIZON - top, color)
    pyxel.dither(1.0)
    pyxel.camera(0, -DROP)
    if clock < BREAKS:
        shake = (clock % 4 - 2) * (clock >= CRACKS)
        draw_body(CROWN_SPOT + shake, clock)
        draw_eyes(CROWN_SPOT + shake, clock, True)
        if clock >= CRACKS:
            pyxel.line(CROWN_SPOT - 20, CROWN_Y - 10, CROWN_SPOT + 4, CROWN_Y + 12, FOAM)
            pyxel.line(CROWN_SPOT + 4, CROWN_Y + 12, CROWN_SPOT + 22, CROWN_Y - 4, FOAM)
    for dx, dy, radius in BODY if clock >= BREAKS else ():
        x = CROWN_SPOT + dx + dx * gone // 12
        y = CROWN_Y + dy + gone * gone // 30
        pyxel.circ(x, y, max(1, radius - gone // 6), ICE if radius % 2 else MIST)
    pyxel.camera()
    if BREAKS <= clock < BREAKS + 6:
        pyxel.dither(0.5)
        pyxel.rect(0, 0, pyxel.width, pyxel.height, FOAM)
        pyxel.dither(1.0)
    draw_light(FIND_AIM, 1, 0, clock)
    draw_shore(CROWN_ROCK, ALL_LIT, 0, True)


def counting(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.rect(0, 90, pyxel.width, HORIZON - 90, STORM)
    open_sea(clock, INK, STORM)
    for boat in range(min(FLEET, max(0, clock - COUNT_FROM) // COUNT_EVERY)):
        x = DOCK_X + boat * DOCK_GAP
        blit("Boat icon", x, DOCK_Y + (clock // 30 + boat) % 2, False, PROP)
        pyxel.pset(x, DOCK_Y - 6, LAMP)
    if clock >= COUNT_FROM + FLEET * COUNT_EVERY and clock // 20 % 2:
        pyxel.rectb(EMPTY_X - 4, DOCK_Y - 5, 8, 6, SLATE)
    gallery("Maud", LAMP)


def foghorn(clock: int) -> None:
    draw_backdrop(MURK, clock, 0)
    aim = FIND_AIM if clock >= FOG_BOAT.begin else LOST_AIM + clock // 2
    draw_light(aim, 2, 0, clock)
    horn_notes(220, 150, clock - HORN_FROM, NOTE_EVERY)
    x, y = FOG_BOAT.place(clock)
    smack(x, y, HERO)
    draw_fog(clock)
    draw_shore(MURK, ALL_LIT, 0, True)
    draw_weather(MURK, aim, 2, clock, 0)


HORN_SHOT = Shot(
    230,
    foghorn,
    (),
    ("OUT IN THE FOG: THREE NOTES.", "A HORN. THEIR OLD TUNE."),
    "T200 Q100 @3 V20 O6 L64 C R2",
)
