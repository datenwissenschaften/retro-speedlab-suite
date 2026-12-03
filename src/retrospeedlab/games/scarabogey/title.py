import pyxel

from retrospeedlab.games.scarabogey.draw import big_glyph, scaled_sprite
from retrospeedlab.games.scarabogey.layout import FRAME, UNLOCKED
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, GRASS, INK, LEAF, LIME, MOSS, NIGHT, RED, SKY, STONE
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.tuning import SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.font import ADVANCE
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 14
HOOK = "SHE RIDES THE BALL. HEDGES ARE OPTIONAL."
TITLE_INK = TitleInk(CREAM, INK, GOLD)
LOGO = "SCARABOGEY"
LOGO_SCALE = 3
LOGO_COLORS = (GOLD,) * 5 + (LIME,) + (CREAM,) * 4
HORIZON = 70
STRIPE = 12
CUP_X, CUP_Y = 206, 170
ROLL_LOOP = 300
ROLL_Y = 172
HEDGE_TOP = 62
HERO_SCALE = 2
BALL_RADIUS = 9
GROUND_TOP = 196


def draw_lawn(frame: int) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HORIZON, SKY)
    pyxel.dither(0.5)
    pyxel.rect(0, HORIZON - 14, SCREEN_WIDTH, 14, CREAM)
    pyxel.dither(1.0)
    for band in range(HORIZON, SCREEN_HEIGHT, STRIPE):
        pyxel.rect(0, band, SCREEN_WIDTH, STRIPE, GRASS if band // STRIPE % 2 else LEAF)
    for x in range(0, SCREEN_WIDTH, 8):
        bump = (x * 7 + frame // 30) % 3
        pyxel.circ(x + 4, HEDGE_TOP + 4 - bump, 6, MOSS)
        pyxel.circ(x + 3, HEDGE_TOP + 3 - bump, 3, LEAF)
    pyxel.rect(0, HEDGE_TOP + 4, SCREEN_WIDTH, 6, MOSS)


def draw_logo(frame: int) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        hop = 3 if (frame // 5 - index) % 20 == 0 else 0
        x = left + index * advance
        big_glyph(character, x + 2, LOGO_Y + 3 - hop, NIGHT, LOGO_SCALE)
        big_glyph(character, x, LOGO_Y - hop, LOGO_COLORS[index], LOGO_SCALE)


def draw_green(frame: int) -> None:
    pyxel.elli(CUP_X - 22, CUP_Y - 9, 44, 18, LIME)
    pyxel.circ(CUP_X, CUP_Y, 4, INK)
    wave = frame // 10 % 2
    pyxel.line(CUP_X + 1, CUP_Y - 1, CUP_X + 1, CUP_Y - 28, CREAM)
    pyxel.tri(CUP_X + 2, CUP_Y - 28, CUP_X + 2, CUP_Y - 18, CUP_X + 15 + wave, CUP_Y - 23 - wave, RED)


def draw_roller(frame: int) -> None:
    phase = frame % ROLL_LOOP
    x = -20 + phase * (CUP_X + 20) // (ROLL_LOOP * 2 // 3) if phase < ROLL_LOOP * 2 // 3 else CUP_X
    if x >= CUP_X:
        scaled_sprite("Portrait", (CUP_X - 40, ROLL_Y - 44 - (frame // 8) % 2 * 2), 3)
        return
    pyxel.elli(x - 10, ROLL_Y + 4, 21, 8, MOSS)
    pyxel.circ(x, ROLL_Y, BALL_RADIUS, CREAM)
    pyxel.circ(x - 4 + phase // 4 % 3 * 3, ROLL_Y - 3, 1, STONE)
    pose = "KessaStride" if phase // 6 % 2 else "Kessa"
    scaled_sprite(pose, (x, ROLL_Y - BALL_RADIUS - 13), HERO_SCALE)


def draw_title(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_lawn(frame)
    draw_logo(frame)
    draw_green(frame)
    draw_roller(frame)
    pyxel.rect(0, GROUND_TOP, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_TOP, NIGHT)
    pyxel.line(0, GROUND_TOP, SCREEN_WIDTH, GROUND_TOP, MOSS)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[UNLOCKED]), frame, TITLE_INK)
