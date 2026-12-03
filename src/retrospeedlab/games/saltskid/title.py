import math

import pyxel

from retrospeedlab.games.saltskid.draw import Paint, Pose, big_glyph, draw_shadow, draw_skiff
from retrospeedlab.games.saltskid.layout import FRAME, UNLOCKED
from retrospeedlab.games.saltskid.looks import LOOKS, PLAYER
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, NIGHT, ORANGE, ROSE, SALT, SKY, SLATE
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.trig import TURN
from retrospeedlab.games.saltskid.tuning import SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.font import ADVANCE
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 11
HOOK = "SLIDE SIDEWAYS. FILL THE SAIL. LET GO."
TITLE_INK = TitleInk(SALT, NIGHT, GOLD)
LOGO = "SALTSKID"
LOGO_SCALE = 4
HORIZON = 112
SKY_BANDS = ((0, NIGHT), (30, DUSK), (64, ROSE), (88, ORANGE), (104, GOLD))
RIDGE = ((0, 98), (24, 86), (52, 94), (80, 80), (112, 92), (140, 84), (176, 96), (208, 82), (232, 90), (256, 86))
SUN_X, SUN_Y, SUN_RADIUS = 196, 90, 18
BLEND = 4
MIRAGE = 3
CRUST = 14
CRUST_SHIFT = 23
SHADE_TOP, SHADE_BLEND = 194, 8
CRACK_ROWS = 8
SKIFF_Y = 156
SKIFF_SCALE = 2.5
SKIFF_LOOP = 256
SPRAY_PUFFS = 6


def draw_sky() -> None:
    for (top, color), (bottom, _) in zip(SKY_BANDS, (*SKY_BANDS[1:], (HORIZON, 0))):
        pyxel.rect(0, top, SCREEN_WIDTH, bottom - top, color)
        pyxel.dither(0.5)
        pyxel.rect(0, bottom - BLEND, SCREEN_WIDTH, BLEND, color)
        pyxel.dither(1.0)
    pyxel.circ(SUN_X, SUN_Y, SUN_RADIUS, GOLD)
    pyxel.circ(SUN_X, SUN_Y, SUN_RADIUS - 4, SALT)
    for (x0, y0), (x1, y1) in zip(RIDGE, RIDGE[1:]):
        for x in range(x0, x1):
            top = y0 + (y1 - y0) * (x - x0) // (x1 - x0)
            pyxel.line(x, top, x, HORIZON, DUSK)
            pyxel.pset(x, top, SLATE)


def draw_flat(frame: int) -> None:
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, SCREEN_HEIGHT - HORIZON, SALT)
    pyxel.dither(0.5)
    pyxel.rect(0, HORIZON + 1, SCREEN_WIDTH, MIRAGE, SKY)
    pyxel.dither(1.0)
    for row in range(CRACK_ROWS):
        depth = (row + frame / 32) % CRACK_ROWS
        y = HORIZON + MIRAGE + int(depth * depth * 2)
        gap = CRUST + int(depth * CRUST)
        shift = row * CRUST_SHIFT % gap
        for x in range(-shift, SCREEN_WIDTH, gap):
            pyxel.line(x, y, x + gap - 3, y, HAZE)
            pyxel.line(x + gap - 3, y, x + gap - 1, y - 2 - int(depth), SLATE)
    pyxel.line(0, HORIZON, SCREEN_WIDTH, HORIZON, SLATE)
    pyxel.dither(0.5)
    pyxel.rect(0, SHADE_TOP - SHADE_BLEND, SCREEN_WIDTH, SHADE_BLEND, DUSK)
    pyxel.dither(1.0)
    pyxel.rect(0, SHADE_TOP, SCREEN_WIDTH, SCREEN_HEIGHT - SHADE_TOP, DUSK)


def draw_logo(frame: int) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        hop = 2 if (frame // 6 - index) % 16 == 0 else 0
        x = left + index * advance
        big_glyph(character, x + 3, LOGO_Y + 4 - hop, NIGHT, LOGO_SCALE)
        big_glyph(character, x, LOGO_Y - hop, SALT if index < len("SALT") else GOLD, LOGO_SCALE)


def draw_sailing(frame: int) -> None:
    phase = frame % SKIFF_LOOP
    x = phase * (SCREEN_WIDTH + 80) / SKIFF_LOOP - 40
    sway = math.sin(phase / 18) * 0.35
    angle = int(sway * TURN / (2 * math.pi)) % TURN
    for puff in range(SPRAY_PUFFS):
        age = (frame + puff * 5) % 30
        pyxel.circ(x - 22 - age, SKIFF_Y + 6 + (puff % 3 - 1) * age // 4, max(1, 4 - age // 8), HAZE)
    look = LOOKS[PLAYER]
    pose = Pose(x, SKIFF_Y, angle, SKIFF_SCALE)
    draw_shadow(pose, 0)
    draw_skiff(pose, Paint(look.hull, look.trim, GOLD if frame // 30 % 2 else SKY, 1))


def draw_title(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_sky()
    draw_flat(frame)
    draw_logo(frame)
    draw_sailing(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[UNLOCKED]), frame, TITLE_INK)
