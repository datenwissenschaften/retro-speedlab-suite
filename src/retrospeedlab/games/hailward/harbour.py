import pyxel

from retrospeedlab.games.hailward.cast import HERO, PROP, STRIDE, act, blit, horn_notes, pose
from retrospeedlab.games.hailward.palette import AMBER, GULL, INK, LAMP, MIST, RUST, SEA, SLATE, STORM, SWELL
from retrospeedlab.games.hailward.scene import draw_shore
from retrospeedlab.games.hailward.sea import draw_sea
from retrospeedlab.games.hailward.tuning import HORIZON
from retrospeedlab.games.shared.cutscene import Move

ALL_LIT = 0xFF
DUSK_BANDS = ((0, STORM), (40, SLATE), (84, GULL), (118, MIST), (136, AMBER))
SUN = (200, HORIZON)
WATERLINE = 188
DECK = 10
CASTS_OFF, GONE = 30, 180
SAIL = Move(("Smack",), STRIDE, (150, WATERLINE), (300, WATERLINE - 8), CASTS_OFF, GONE, 0, False, HERO)
QUAY_TOP = 198
WAVES_FROM = 40
FAREWELL_MOVES = (
    pose(("Maud",), (108, QUAY_TOP), (0, WAVES_FROM), PROP),
    pose(("Maud wave", "Maud"), (108, QUAY_TOP), (WAVES_FROM, 255), PROP),
)
HORN_FROM, NOTE_EVERY = 24, 24
FAR_BOAT = (204, 128)
RAIL_Y = 176
CLOSE = 3
MAUD_SPOT = (96, 198)


def dusk(clock: int) -> None:
    for top, color in DUSK_BANDS:
        pyxel.rect(0, top, pyxel.width, HORIZON - top, color)
    pyxel.circ(*SUN, 14, LAMP)
    pyxel.rect(0, HORIZON, pyxel.width, 1, AMBER)


def smack(x: int, y: int, scale: int) -> None:
    blit("Smack", x, y, False, scale)
    blit("Meg", x + 5 * scale, y - DECK * scale // 2 - 1, False, scale // 2 or 1)


def departure(clock: int) -> None:
    dusk(clock)
    draw_sea(clock, 0)
    draw_shore(0, ALL_LIT, 0, False)
    x, y = SAIL.place(clock)
    smack(x, y, HERO)
    for move in FAREWELL_MOVES:
        act(move, clock)


def open_sea(clock: int, water: int, crest: int) -> None:
    pyxel.rect(0, HORIZON, pyxel.width, pyxel.height - HORIZON, water)
    for row, y in enumerate(range(HORIZON + 3, RAIL_Y, 5)):
        drift = (clock // 4 + row * 13) % 24
        for x in range(-drift, pyxel.width, 24):
            pyxel.line(x, y, x + 5, y, crest)


def gallery(name: str, lamp: int) -> None:
    pyxel.rect(0, 60, 26, RAIL_Y - 60, INK)
    pyxel.rect(2, 64, 22, RAIL_Y - 68, lamp)
    pyxel.line(8, 64, 8, RAIL_Y - 5, LAMP)
    blit(name, *MAUD_SPOT, False, CLOSE)
    pyxel.rect(0, RAIL_Y, pyxel.width, 2, INK)
    pyxel.line(0, RAIL_Y + 1, pyxel.width, RAIL_Y + 1, RUST)
    for post in range(6, pyxel.width, 22):
        pyxel.rect(post, RAIL_Y, 2, pyxel.height - RAIL_Y, INK)


def farewell(clock: int) -> None:
    dusk(clock)
    open_sea(clock, SEA, SWELL)
    blit("Smack", FAR_BOAT[0], FAR_BOAT[1] + clock // 20 % 2, False, PROP)
    horn_notes(FAR_BOAT[0], FAR_BOAT[1] - 18, clock - HORN_FROM, NOTE_EVERY)
    names = ("Maud wave", "Maud") if clock >= HORN_FROM + 3 * NOTE_EVERY else ("Maud",)
    gallery(names[clock // STRIDE % len(names)], AMBER)
