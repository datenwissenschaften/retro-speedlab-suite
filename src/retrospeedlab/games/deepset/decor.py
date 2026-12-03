import pyxel

from retrospeedlab.games.deepset.palette import (
    ASH,
    BONE,
    CLAY,
    GOLD,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RED,
    SKY,
    STONE,
    TEAL,
    UMBER,
)
from retrospeedlab.games.deepset.themes import Theme
from retrospeedlab.games.deepset.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT

STRATA_PARALLAX = 4
STRATA_GAP = 30
STRATA_DEPTH = 12
STRATA_SHADE = 0.35
DECOR_PARALLAX = 2
DECOR_GAP = 56
DECOR_SALT = 89
DECOR_MARGIN = 24
LANDMARK_SPAN = 120
HERO_LIGHT = 30
HERO_LIGHT_SHADE = 0.1
TWINKLE = 12


def draw_strata(theme: Theme, camera: int) -> None:
    shift = camera // STRATA_PARALLAX
    for band in range(-1, VIEW_HEIGHT // STRATA_GAP + 2):
        layer = band + shift // STRATA_GAP
        y = PLAYFIELD_TOP + band * STRATA_GAP - shift % STRATA_GAP
        pyxel.dither(STRATA_SHADE)
        pyxel.rect(0, y, SCREEN_WIDTH, STRATA_DEPTH, NIGHT)
        pyxel.dither(1.0)
        for x in range(0, SCREEN_WIDTH, 16):
            dip = (x * 7 + layer * 13) % 5 - 2
            pyxel.line(x, y + dip, x + 15, y + (x * 7 + 16 * 7 + layer * 13) % 5 - 2, theme.haze)


def draw_hero_light(x: int, y: int, theme: Theme) -> None:
    pyxel.dither(HERO_LIGHT_SHADE)
    pyxel.circ(x, y, HERO_LIGHT, theme.glow)
    pyxel.dither(1.0)


def roots(x: int, y: int, seed: int, frame: int) -> None:
    length = 18 + seed % 22
    for step in range(0, length, 3):
        sway = (step // 6 + seed) % 3 - 1
        pyxel.line(x + sway, y + step, x + sway, y + step + 3, CLAY if step % 9 else UMBER)
    pyxel.line(x, y + length // 2, x + 4, y + length // 2 + 6, UMBER)


def chains(x: int, y: int, seed: int, frame: int) -> None:
    length = 24 + seed % 30
    for link in range(0, length, 4):
        pyxel.rectb(x - (link // 4) % 2, y + link, 2 + (link // 4) % 2, 4, ASH)
    pyxel.line(x, y + length, x + 3, y + length + 3, STONE)
    pyxel.line(x + 3, y + length + 3, x + 3, y + length, STONE)


def glowworms(x: int, y: int, seed: int, frame: int) -> None:
    length = 20 + seed % 34
    for bead in range(0, length, 4):
        pyxel.pset(x, y + bead, TEAL)
    pyxel.circ(x, y + length, 1, SKY if (frame // TWINKLE + seed) % 3 else BONE)


def lava_cracks(x: int, y: int, seed: int, frame: int) -> None:
    color = ORANGE if (frame // TWINKLE + seed) % 4 else GOLD
    points = [(x + (step * 5 + seed) % 9 - 4, y + step * 7) for step in range(6)]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        pyxel.line(ax, ay, bx, by, RED)
        pyxel.pset(ax, ay, color)


def icicles(x: int, y: int, seed: int, frame: int) -> None:
    for offset in range(0, 18, 6):
        length = 6 + (seed + offset) % 10
        pyxel.tri(x + offset, y, x + offset + 4, y, x + offset + 2, y + length, SKY)
        pyxel.line(x + offset + 1, y, x + offset + 2, y + length - 2, BONE)


def veins(x: int, y: int, seed: int, frame: int) -> None:
    color = RED if (frame // (TWINKLE * 2)) % 2 else PLUM
    for branch in range(3):
        pyxel.line(x, y + branch * 10, x + (branch * 9 + seed) % 15 - 7, y + branch * 10 + 12, color)
    pyxel.line(x, y, x, y + 30, color)


def eggs(x: int, y: int, seed: int, frame: int) -> None:
    for egg in range(3):
        ex, ey = x + egg * 7, y + (egg * 5 + seed) % 6
        pyxel.elli(ex, ey, 6, 8, PLUM)
        pyxel.pset(ex + 2, ey + 2, BONE)


DECOR = (roots, chains, glowworms, lava_cracks, icicles, veins, eggs)


def draw_decor(depth: int, camera: int, frame: int) -> None:
    shift = camera // DECOR_PARALLAX
    first = shift // DECOR_GAP - 1
    for index in range(first, first + VIEW_HEIGHT // DECOR_GAP + 3):
        seed = (index * DECOR_SALT) % 251
        x = DECOR_MARGIN + seed * 7 % (SCREEN_WIDTH - 2 * DECOR_MARGIN)
        DECOR[depth](x, PLAYFIELD_TOP + index * DECOR_GAP - shift, seed, frame)


def root_ball(x: int, y: int, frame: int) -> None:
    pyxel.elli(x - 34, y - 16, 68, 30, UMBER)
    pyxel.elli(x - 28, y - 12, 56, 20, CLAY)
    for tendril in range(9):
        tx = x - 30 + tendril * 7
        pyxel.line(tx, y + 8, tx + (tendril % 3 - 1) * 5, y + 40 + tendril % 4 * 8, CLAY)


def well_bucket(x: int, y: int, frame: int) -> None:
    pyxel.line(x, y - 90, x, y - 14, ASH)
    pyxel.line(x - 16, y - 14, x, y - 26, STONE)
    pyxel.line(x + 16, y - 14, x, y - 26, STONE)
    pyxel.rect(x - 18, y - 14, 36, 30, CLAY)
    pyxel.rectb(x - 18, y - 14, 36, 30, UMBER)
    pyxel.line(x - 18, y - 4, x + 17, y - 4, ASH)
    pyxel.line(x - 18, y + 8, x + 17, y + 8, ASH)
    pyxel.rect(x - 15, y - 12, 30, 2, TEAL)


def glow_curtain(x: int, y: int, frame: int) -> None:
    for strand in range(16):
        sx = x - 45 + strand * 6
        length = 30 + (strand * 37) % 40
        pyxel.line(sx, y - 40, sx, y - 40 + length, TEAL if strand % 2 else MOSS)
        if (frame // TWINKLE + strand) % 4:
            pyxel.circ(sx, y - 40 + length, 1, SKY)


def lava_fall(x: int, y: int, frame: int) -> None:
    pyxel.rect(x - 8, y - 70, 16, 120, RED)
    for drop in range(0, 120, 6):
        dx, dy = x - 5 + drop % 9, y - 70 + (drop + frame) % 120
        pyxel.line(dx, dy, dx, dy + 4, GOLD)
    pyxel.elli(x - 26, y + 44, 52, 12, ORANGE)


def ice_crystal(x: int, y: int, frame: int) -> None:
    pyxel.tri(x, y - 60, x - 22, y + 20, x + 22, y + 20, SKY)
    pyxel.tri(x - 26, y - 20, x - 38, y + 20, x - 14, y + 20, TEAL)
    pyxel.tri(x + 28, y - 30, x + 16, y + 20, x + 40, y + 20, TEAL)
    pyxel.line(x, y - 56, x - 6, y + 18, BONE)


def ribcage(x: int, y: int, frame: int) -> None:
    pyxel.line(x, y - 50, x, y + 40, BONE)
    for rib in range(6):
        ry = y - 44 + rib * 14
        reach = 30 - abs(rib - 2) * 5
        for side in (-1, 1):
            pyxel.line(x, ry, x + side * reach, ry + 8, ASH)
            pyxel.line(x + side * reach, ry + 8, x + side * (reach - 6), ry + 16, ASH)
    pyxel.circ(x, y - 54, 8, BONE)
    pyxel.circ(x - 3, y - 55, 1, NIGHT)
    pyxel.circ(x + 3, y - 55, 1, NIGHT)


def nest(x: int, y: int, frame: int) -> None:
    pyxel.elli(x - 50, y - 6, 100, 30, UMBER)
    for egg in range(6):
        eggs(x - 44 + egg * 15, y - 18, egg * 3, frame)


LANDMARKS = (root_ball, well_bucket, glow_curtain, lava_fall, ice_crystal, ribcage, nest)
LANDMARK_X = (176, 70, 128, 200, 60, 128, 128)


def draw_landmark(depth: int, shaft_height: int, camera: int, frame: int) -> None:
    offset = (shaft_height // 2 - camera - VIEW_HEIGHT // 2) // DECOR_PARALLAX
    y = PLAYFIELD_TOP + VIEW_HEIGHT // 2 + offset
    if -LANDMARK_SPAN < y < PLAYFIELD_TOP + VIEW_HEIGHT + LANDMARK_SPAN:
        LANDMARKS[depth](LANDMARK_X[depth], y, frame)
