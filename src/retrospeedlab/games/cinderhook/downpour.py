import pyxel

from retrospeedlab.games.cinderhook.backdrop import draw_town
from retrospeedlab.games.cinderhook.boss_art import cloud, tank
from retrospeedlab.games.cinderhook.cast import HERO, blit, flick, sky
from retrospeedlab.games.cinderhook.draw import recolor
from retrospeedlab.games.cinderhook.palette import BARK, CYAN, DUSK, FOG, GREEN, PLUM, SLATE
from retrospeedlab.games.cinderhook.props import paper_lantern
from retrospeedlab.games.cinderhook.themes import THEMES

ROOF_Y = 176
LANTERNS = 7
LANTERN_SAG = 14
STAND_X = 46
SPIRE_X, SPIRE_WIDTH = 128, 30
PLATFORM_WIDTH = 76
RACK_X = 106
SOAKED = ((GREEN, SLATE), (CYAN, FOG))
TILT = 64
DROOP = 60


def lantern_string(y: int, lit: tuple[bool, ...], clock: int) -> None:
    gap = pyxel.width // LANTERNS
    points = [
        (x, y + LANTERN_SAG * 4 * x * (pyxel.width - x) // pyxel.width**2) for x in range(0, pyxel.width + 1, gap // 2)
    ]
    for start, end in zip(points, points[1:]):
        pyxel.line(start[0], start[1] - 2, end[0], end[1] - 2, BARK)
    for index, on in enumerate(lit):
        x, hang = points[2 * index + 1]
        if on:
            paper_lantern(x, hang, index, clock)
            continue
        pyxel.elli(x - 3, hang, 7, 7, DUSK)
        pyxel.pset(x, hang + 8 + clock // 4 % 6, CYAN)


def douser(x: int, y: int, clock: int, hits: int) -> None:
    cloud(x, y, clock)
    tank(x, y, clock, hits)


def douse(clock: int) -> None:
    sky(1, clock)
    draw_town(THEMES[1], clock // 4, clock)
    x = 300 - (clock - 16) * 2
    gap = pyxel.width // LANTERNS
    lantern_string(96, tuple(x > gap // 2 + index * gap for index in range(LANTERNS)), clock)
    pyxel.rect(0, ROOF_Y, pyxel.width, pyxel.height - ROOF_Y, DUSK)
    pyxel.rect(STAND_X - 16, ROOF_Y - 4, 32, 4, BARK)
    if x < STAND_X + 20:
        recolor(SOAKED)
    for index in range(3):
        blit("Rocket", STAND_X - 10 + index * 10, ROOF_Y - 4, False, HERO)
    pyxel.pal()
    douser(x, 46, clock, 0)


def spire(platform: int) -> None:
    for row in range(platform, pyxel.height + TILT, 8):
        taper = (row - platform) // 12
        pyxel.rect(SPIRE_X - SPIRE_WIDTH // 2 - taper, row, SPIRE_WIDTH + 2 * taper, 8, PLUM if row // 8 % 2 else DUSK)
    pyxel.rect(SPIRE_X - PLATFORM_WIDTH // 2, platform, PLATFORM_WIDTH, 5, BARK)
    pyxel.rect(RACK_X - 6, platform - 6, 12, 6, SLATE)


def spire_sky(clock: int) -> None:
    sky(5, clock)
    draw_town(THEMES[5], 0, clock)


def stranded(clock: int) -> None:
    spire_sky(clock)
    tilt = max(0, TILT - clock)
    pyxel.camera(0, tilt)
    spire(110)
    blit("Rocket", RACK_X + (clock // 6 % 2 if clock > TILT else 0), 104, False, HERO)
    douser(150, 74 + clock // 20 % 2, clock, 0)
    pyxel.camera()


def damp(clock: int) -> None:
    spire_sky(clock)
    lantern_string(150, tuple(clock >= 70 + index * 12 for index in range(LANTERNS)), clock)
    spire(110)
    blit("Rocket", RACK_X, 104, False, HERO)
    drift = max(0, clock - DROOP)
    pyxel.dither(max(0.2, 1 - drift / 80))
    douser(150 + drift, 78 + min(clock, DROOP) // 6 - drift // 2, clock, 6)
    pyxel.dither(1.0)
    flick("Flick raise" if clock >= DROOP else "Flick stand", (126, 110), False, HERO, clock, 3 + (clock >= DROOP))
