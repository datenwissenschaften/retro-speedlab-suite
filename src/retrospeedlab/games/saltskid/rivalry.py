import pyxel

from retrospeedlab.games.saltskid.cast import FIGURE, blit
from retrospeedlab.games.saltskid.draw import Paint, Pose, draw_shadow, draw_skiff
from retrospeedlab.games.saltskid.looks import LOOKS, PLAYER, SAIL_COLORS
from retrospeedlab.games.saltskid.palette import CREAM, DUSK, GOLD, HAZE, NIGHT, RED, SALT, SAND
from retrospeedlab.games.saltskid.racers import draw_glow
from retrospeedlab.games.saltskid.rig import SHIRTS, Sail, patched, plain, yacht
from retrospeedlab.games.saltskid.title import draw_flat, draw_sky
from retrospeedlab.games.saltskid.trig import TURN

FACE_SCALE, FACE_FOOT = 6, 178
LOOKS_UP, GOGGLES_DOWN = 56, 96
LENS = (104, 114)
STREAKS = 7
CHAMP_GROUND, CHAMP_STOP, CHAMP_PARKS, UNFURLS = 170, 150, 70, 76
CORNER, RING, LANE = (128, 100), 64, 15
SLIDE_DEGREES, SLIDES_FROM, CHARGE_EVERY, BOOSTS_AT = 1.7, 30, 28, 150
SKIFF_SCALE = 3.0
BOOST_SPEED = 4


def vow(clock: int) -> None:
    draw_sky()
    draw_flat(clock)
    patched(Sail(36, 36, 170, 176, round(pyxel.sin(clock * 5) * 8)), len(SHIRTS))
    face = "Pell downcast" if clock < LOOKS_UP else "Pell bare" if clock < GOGGLES_DOWN else "Pell"
    drop = max(0, 4 - (clock - GOGGLES_DOWN)) if clock >= GOGGLES_DOWN else 0
    blit(face, 128, FACE_FOOT - drop, False, FACE_SCALE)
    if clock < GOGGLES_DOWN:
        return
    shine = (clock - GOGGLES_DOWN) % 40
    if shine < 10:
        for dx, dy in ((-shine, 0), (shine, 0), (0, -shine // 2), (0, shine // 2)):
            pyxel.line(*LENS, LENS[0] + dx, LENS[1] + dy, SALT)
    for streak in range(STREAKS):
        x = 280 - (clock * 6 + streak * 53) % 320
        pyxel.line(x, 50 + streak * 17, x + 18 + streak % 3 * 8, 50 + streak * 17, SALT)


def champion(clock: int) -> None:
    draw_sky()
    draw_flat(clock * 2)
    glide = min(CHAMP_PARKS, clock)
    x = CHAMP_STOP + (CHAMP_PARKS - glide) * (CHAMP_PARKS - glide) // 20
    top = CHAMP_GROUND - 22 - min(110, max(0, clock - UNFURLS) * 4)
    pyxel.dither(0.5)
    pyxel.elli(x - 70, CHAMP_GROUND - 2, 150, 7, NIGHT)
    pyxel.dither(1.0)
    plain(Sail(x + 20, top, CHAMP_GROUND - 18, -104, 6), GOLD, SALT)
    yacht(x, CHAMP_GROUND, 64, (DUSK, GOLD), "Marshal", False)
    if clock >= UNFURLS + 28:
        for spark in range(3):
            phase = (clock + spark * 13) % 39
            if phase < 8:
                sx, sy = x - 10 - spark * 26, top + 30 + spark * 22
                pyxel.line(sx - phase // 2, sy, sx + phase // 2, sy, SALT)
                pyxel.line(sx, sy - phase // 2, sx, sy + phase // 2, SALT)
    blit("Pell stand", 34, 186, False, FIGURE)


def bend() -> None:
    pyxel.cls(SALT)
    for crack in range(12):
        x, y = crack * 41 % 256, crack * 67 % 190
        pyxel.line(x, y, x + 9, y + 3, HAZE)
    pyxel.circ(*CORNER, RING + LANE + 2, RED)
    pyxel.circ(*CORNER, RING + LANE, SAND)
    pyxel.circ(*CORNER, RING - LANE, RED)
    pyxel.circ(*CORNER, RING - LANE - 2, CREAM)
    for kerb in range(0, 360, 12):
        for edge in (RING + LANE + 1, RING - LANE - 1):
            x, y = CORNER[0] + pyxel.cos(kerb) * edge, CORNER[1] + pyxel.sin(kerb) * edge
            pyxel.circ(x, y, 1, SALT if kerb // 12 % 2 else RED)


def slide(clock: int) -> None:
    bend()
    look = LOOKS[PLAYER]
    for trail in range(10, 0, -1):
        angle = 90 - (clock - trail * 3) * SLIDE_DEGREES
        if SLIDES_FROM <= clock - trail * 3 < BOOSTS_AT:
            pyxel.circ(CORNER[0] + pyxel.cos(angle) * RING, CORNER[1] + pyxel.sin(angle) * RING, trail // 3, HAZE)
    angle = 90 - min(clock, BOOSTS_AT) * SLIDE_DEGREES
    flown = max(0, clock - BOOSTS_AT) * BOOST_SPEED
    x = CORNER[0] + pyxel.cos(angle) * RING + pyxel.sin(angle) * flown
    y = CORNER[1] + pyxel.sin(angle) * RING - pyxel.cos(angle) * flown
    sliding = SLIDES_FROM <= clock < BOOSTS_AT
    drift = min(40, (clock - SLIDES_FROM) * 2) if sliding else 0
    heading = round((angle - 90 - drift) * TURN / 360) % TURN
    charge = min(len(SAIL_COLORS) - 1, (min(clock, BOOSTS_AT - 1) - SLIDES_FROM) // CHARGE_EVERY)
    pose = Pose(x, y, heading, SKIFF_SCALE)
    draw_shadow(pose, 0)
    if clock >= BOOSTS_AT:
        draw_glow(x, y, clock)
    draw_skiff(pose, Paint(look.hull, look.trim, SAIL_COLORS[charge] if clock >= SLIDES_FROM else look.sail, -1))
