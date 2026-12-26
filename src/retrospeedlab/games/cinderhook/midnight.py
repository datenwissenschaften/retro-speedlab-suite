import pyxel

from retrospeedlab.games.cinderhook.backdrop import (
    FAR_BODY,
    FAR_SCREEN_Y,
    FAR_TOP,
    FAR_WINDOW,
    NEAR_BODY,
    NEAR_SCREEN_Y,
    NEAR_TOP,
    NEAR_WINDOW,
    layer,
)
from retrospeedlab.games.cinderhook.cast import HERO, LAB_INK, blit, sky
from retrospeedlab.games.cinderhook.draw import glow
from retrospeedlab.games.cinderhook.palette import BONE, CYAN, DUSK, FOG, GOLD, GREEN, NIGHT, ORANGE, PLUM, SLATE
from retrospeedlab.games.cinderhook.props import paper_lantern
from retrospeedlab.games.cinderhook.sparkle import bloom, clock_face
from retrospeedlab.games.shared.cutscene import Shot
from retrospeedlab.games.shared.lab import draw_bricks

WALL_Y = 150
STREET_Y = 178
TOWER = (40, 84)
SPIRE = (222, 122)
ARLO = (128, WALL_Y + 10)
LAUNCH, BURSTS = 8, 100
APEX = (156, 86)
TRAIL = 6


def wall_scene(clock: int, minute: int) -> None:
    sky(1, clock)
    layer(FAR_TOP, FAR_SCREEN_Y, 0, ((FAR_BODY, DUSK), (FAR_WINDOW, GOLD)))
    layer(NEAR_TOP, NEAR_SCREEN_Y + 8, 0, ((NEAR_BODY, NIGHT), (NEAR_WINDOW, GOLD)))
    pyxel.rect(TOWER[0] - 12, TOWER[1] - 8, 24, WALL_Y, PLUM)
    pyxel.tri(TOWER[0] - 15, TOWER[1] - 8, TOWER[0] + 15, TOWER[1] - 8, TOWER[0], TOWER[1] - 30, PLUM)
    clock_face(TOWER[0], TOWER[1] + 6, 9, minute)
    pyxel.rect(SPIRE[0] - 3, SPIRE[1], 6, WALL_Y - SPIRE[1], PLUM)
    pyxel.tri(SPIRE[0] - 3, SPIRE[1], SPIRE[0] + 3, SPIRE[1], SPIRE[0], SPIRE[1] - 10, PLUM)
    draw_bricks(LAB_INK, 0, WALL_Y, pyxel.width, STREET_Y)
    pyxel.rect(0, WALL_Y - 3, pyxel.width, 4, FOG)
    pyxel.rect(0, STREET_Y, pyxel.width, pyxel.height - STREET_Y, DUSK)


def alone(clock: int) -> None:
    wall_scene(clock, 59)
    pyxel.line(ARLO[0] + 36, WALL_Y - 3, ARLO[0] + 36, WALL_Y - 20, SLATE)
    paper_lantern(ARLO[0] + 36, WALL_Y - 20, 1, clock if clock // 50 % 3 else 0)
    blit("Arlo step" if clock // 30 % 4 == 3 else "Arlo", ARLO[0], ARLO[1], False, HERO)


def rocket(clock: int) -> tuple[int, int]:
    done = min(BURSTS, max(LAUNCH, clock)) - LAUNCH
    span = BURSTS - LAUNCH
    lift = 4 * 30 * done * (span - done) // (span * span)
    return SPIRE[0] + (APEX[0] - SPIRE[0]) * done // span, SPIRE[1] + (APEX[1] - SPIRE[1]) * done // span - lift


def midnight(clock: int) -> None:
    wall_scene(clock, 60 if clock >= 8 else 59)
    if clock < LAUNCH:
        glow(SPIRE[0], SPIRE[1] - 10, 6, ORANGE, 0.5)
        pyxel.pset(SPIRE[0], SPIRE[1] - 12, GOLD)
    if LAUNCH <= clock < BURSTS:
        for back in range(1, TRAIL):
            x, y = rocket(clock - back * 3)
            pyxel.pset(x + back % 2, y + 16, GOLD if back < 3 else ORANGE)
        x, y = rocket(clock)
        blit("Rocket", x, y + 14, False, HERO)
    bloom(APEX, clock - BURSTS, 44, (GREEN, CYAN))
    bloom((APEX[0] - 64, APEX[1] + 14), clock - BURSTS - 20, 30, (GREEN, BONE))
    bloom((APEX[0] + 56, APEX[1] + 20), clock - BURSTS - 34, 30, (CYAN, GREEN))
    name = "Arlo cheer" if clock >= BURSTS else "Arlo glad" if clock >= 50 else "Arlo"
    blit(name, ARLO[0], ARLO[1], False, HERO)


MIDNIGHT = Shot(
    210,
    midnight,
    (),
    ("MIDNIGHT. A ROCKET WHISTLES UP.", "FLICK'S TUNE. THEN: GREEN!"),
    "T150 Q100 @3 V60 O5 L32 CCC R2 R4. O1 L8 C",
)
