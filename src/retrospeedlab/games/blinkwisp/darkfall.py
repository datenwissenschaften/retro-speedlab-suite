import pyxel

from retrospeedlab.games.blinkwisp.bossview import FEEDING
from retrospeedlab.games.blinkwisp.cast import PROP, WALK, blit, carried, nell, wisp
from retrospeedlab.games.blinkwisp.draw import glow, recolor, solid_tile, sprite
from retrospeedlab.games.blinkwisp.fen_home import blanket, clutch
from retrospeedlab.games.blinkwisp.nightscape import HOUSES, darkness, keep, night_sky, shore
from retrospeedlab.games.blinkwisp.palette import (
    BONE,
    BROWN,
    CYAN,
    DEEP,
    DUSK,
    GOLD,
    INK,
    ORANGE,
    PLUM,
    ROSE,
    STONE,
    TEAL,
)
from retrospeedlab.games.blinkwisp.prologue import vista
from retrospeedlab.games.blinkwisp.themes import THEMES
from retrospeedlab.games.blinkwisp.tuning import TILE
from retrospeedlab.games.shared.cutscene import Move

SNUFF, DARK, TURN = 40, 70, 96
IN_THE_DARK = ((BONE, STONE), (BROWN, DUSK), (ROSE, PLUM), (CYAN, DEEP))
DARK_X, DARK_FLOOR, DARK_SCALE, DARK_TUCK = 128, 196, 5, 165
PUPILS = ((4, 7), (10, 7))
DARK_BLANKET = ((TEAL, DEEP), (CYAN, DEEP), (BONE, STONE), (GOLD, DUSK))
FLOOR_TOP, BRAZIER_TOP = 152, 144
BRAZIERS = (64, 128, 192)
RUN_IN, THROWN, BLINK, LANDED = 56, 64, 112, 118
THROW_FROM, BLINK_TO = 104, 214
RUN = nell(WALK, (-12, 168), (THROW_FROM, 168), (0, RUN_IN), False)
CORRIDOR_MOVES = (
    RUN,
    carried(RUN, "Small jar", (10, -10)),
    nell(("Nell side stride",), (THROW_FROM, 168), (THROW_FROM, 168), (RUN_IN, THROWN + 6), False),
    nell(("Nell side",), (THROW_FROM, 168), (THROW_FROM, 168), (THROWN + 6, BLINK), False),
    nell(("Nell side",), (BLINK_TO, 168), (BLINK_TO, 168), (LANDED, 200), False),
)
MOTH_TOP, SPIRE_X, SPIRE_TOP, DEFIANT = 108, 128, 120, 120
MOTE_TRIP, MOTES = 60, 6
SPIRE_MOVES = (Move(("Nell up",), 4, (44, 198), (44, 198), DEFIANT, 200, 0, False, 2),)


def snuffed(clock: int) -> None:
    if clock < TURN:
        out = min(1.0, max(0.0, (clock - SNUFF) / (DARK - SNUFF)))
        flicker = SNUFF <= clock < DARK and clock // 3 % 3 == 0
        vista(clock, 0.0 if flicker else 1.0 - out, "Fen")
        darkness(0.5 * out)
        return
    pyxel.cls(INK)
    recolor(IN_THE_DARK)
    blit("Fen wide", DARK_X, DARK_FLOOR, False, DARK_SCALE)
    recolor(DARK_BLANKET)
    blanket(40, DARK_TUCK, 216, 200)
    clutch(DARK_X, DARK_TUCK)
    pyxel.pal()
    dart = 4 if (clock - TURN) // 18 % 3 == 1 else 0
    left, top = DARK_X - 8 * DARK_SCALE, DARK_FLOOR - 16 * DARK_SCALE
    for column, row in PUPILS:
        pyxel.rect(left + column * DARK_SCALE + 1 + dart, top + row * DARK_SCALE + 1, 3, 3, BONE)


def wisp_at(clock: int) -> int:
    if clock < THROWN:
        return -1
    return min(BLINK_TO, THROW_FROM + (clock - THROWN) * 3)


def corridor(clock: int) -> None:
    pyxel.cls(INK)
    recolor(THEMES[0].stone)
    for x in range(0, pyxel.width, TILE):
        for y in range(0, FLOOR_TOP - TILE, TILE):
            solid_tile("Wall top", x, y)
        solid_tile("Wall face", x, FLOOR_TOP - TILE)
    pyxel.pal()
    recolor(THEMES[0].floor)
    for x in range(0, pyxel.width, TILE):
        for y in range(FLOOR_TOP, 200, TILE):
            solid_tile("Floor", x, y)
    pyxel.pal()
    flight = wisp_at(clock)
    for brazier in BRAZIERS:
        sprite("Brazier", brazier - 8, BRAZIER_TOP, False)
        if flight >= brazier:
            glow(brazier, BRAZIER_TOP + 4, 22, ORANGE, 0.18)
            sprite(f"Flame {(clock // 5 + brazier) % 3 + 1}", brazier - 8, BRAZIER_TOP - 9, False)
    if THROWN <= clock < BLINK:
        for trail in range(1, 4):
            blit("Glint fading", flight - trail * 10, 146, False, PROP)
        wisp(flight, 150, clock, PROP)
    if BLINK <= clock < BLINK + 10:
        blit("Poof" if clock < BLINK + 5 else "Poof fading", THROW_FROM, 160, False, 2)
        blit("Glint", BLINK_TO, 150, False, 2)
    if clock >= LANDED:
        wisp(BLINK_TO + round(pyxel.cos(clock * 6) * 18), 140 + round(pyxel.sin(clock * 6) * 5), clock, PROP)


def drained(clock: int, house: int) -> bool:
    return house < clock // 24


def gloam(clock: int) -> None:
    night_sky(clock, 200)
    keep(SPIRE_X, SPIRE_TOP, 220, 0.0, clock)
    shore(200, -1)
    for house, (x, height) in enumerate(HOUSES):
        if not drained(clock, house):
            pyxel.rect(x + 9, 200 - height + 8, 7, 7, GOLD)
    for mote in range(MOTES):
        trip = (clock + mote * MOTE_TRIP // MOTES) % MOTE_TRIP
        x, height = HOUSES[(mote * 2 + clock // MOTE_TRIP) % len(HOUSES)]
        start_x, start_y = x + 12, 200 - height + 11
        mx = start_x + (SPIRE_X - start_x) * trip // MOTE_TRIP
        my = start_y + (MOTH_TOP - 40 - start_y) * trip // MOTE_TRIP
        pyxel.circ(mx, my, 1, GOLD)
    sway, bob = round(pyxel.sin(clock * 3) * 10), round(pyxel.sin(clock * 7) * 4)
    recolor(FEEDING if clock // 30 % 2 else ())
    blit("Gloam Moth open" if clock // 6 % 2 else "Gloam Moth closed", SPIRE_X + sway, MOTH_TOP + bob, False, 3)
    pyxel.pal()
    if clock >= DEFIANT:
        wisp(58, 160, clock, 2)
