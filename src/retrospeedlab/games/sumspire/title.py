import pyxel

from retrospeedlab.games.shared.font import ADVANCE, GLYPH_HEIGHT, GLYPH_WIDTH, cell, glyph_index
from retrospeedlab.games.sumspire.art import GLUB_CANVASES
from retrospeedlab.games.sumspire.draw import centered, sprite
from retrospeedlab.games.sumspire.palette import DUSK, GOLD, LIME, MIST, NIGHT, ORANGE, STONE, WHITE
from retrospeedlab.games.sumspire.sheet import FONT, glub_name

LOGO = "SUMSPIRE"
LOGO_SCALE = 2
GLYPH_SCALE = 2
STAR_COUNT = 40
SPIRE_LEFT, SPIRE_WIDTH, SPIRE_TOP, SPIRE_BOTTOM = 96, 64, 126, 196
BRICK_WIDTH, BRICK_HEIGHT = 16, 8
CLIMB = ((3, 0), (4, 1), (6, 1), (13, 1), (25, 2), (51, 2), (110, 2), (300, 2))
CLIMB_FRAMES = 32
MEAL_START = 146


def draw_stars(frame: int) -> None:
    for index in range(STAR_COUNT):
        x, y = index * 97 % 256, index * 53 % 200
        twinkle = (index + frame // 8) % 9
        pyxel.pset(x, y, WHITE if twinkle == 0 else STONE if twinkle < 4 else DUSK)


def draw_spire(frame: int) -> None:
    for row, top in enumerate(range(SPIRE_TOP, SPIRE_BOTTOM, BRICK_HEIGHT)):
        offset = row % 2 * BRICK_WIDTH // 2
        for left in range(SPIRE_LEFT - offset, SPIRE_LEFT + SPIRE_WIDTH, BRICK_WIDTH):
            x = max(SPIRE_LEFT, left)
            width = min(left + BRICK_WIDTH, SPIRE_LEFT + SPIRE_WIDTH) - x - 1
            pyxel.rect(x, top, width, BRICK_HEIGHT - 1, STONE if row % 3 else DUSK)
            pyxel.line(x, top, x + width - 1, top, MIST)
    for window in range(3):
        lit = (frame // 20 + window) % 3
        pyxel.rect(SPIRE_LEFT + 12 + window * 16, SPIRE_TOP + 10 + window * 18, 8, 12, GOLD if lit else ORANGE)
    climber(frame)


def climber(frame: int) -> None:
    stage = frame // CLIMB_FRAMES % len(CLIMB)
    power, size = CLIMB[stage]
    phase = frame % CLIMB_FRAMES
    lift = abs(phase - CLIMB_FRAMES // 2) // 3
    width, height = GLUB_CANVASES[size]
    sprite(glub_name(size, "jump" if lift > 3 else "idle"), 128 - width // 2, SPIRE_TOP - height - lift, False)
    centered(128, SPIRE_TOP - height - 10 - lift, str(power), GOLD, 1)
    meal = CLIMB[(stage + 1) % len(CLIMB)][0] - power
    if meal > 0 and phase < CLIMB_FRAMES // 2:
        x = MEAL_START - phase // 2
        sprite("Puffcap 1", x, SPIRE_TOP - 16, True)
        centered(x + 8, SPIRE_TOP - 26, str(meal), LIME, 1)


def big_glyph(character: str, x: int, y: int, color: int) -> None:
    u, v = cell(FONT, glyph_index(character), GLYPH_SCALE)
    width, height = GLYPH_WIDTH * GLYPH_SCALE, GLYPH_HEIGHT * GLYPH_SCALE
    pyxel.pal(1, color)
    pyxel.blt(x + width // 2, y + height // 2, FONT.bank, u, v, width, height, 0, 0.0, LOGO_SCALE)
    pyxel.pal()


def draw_logo(y: int, frame: int) -> None:
    advance = ADVANCE * GLYPH_SCALE * LOGO_SCALE
    left = (pyxel.width - advance * len(LOGO) + GLYPH_SCALE * LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        wobble = (frame // 4 + index) % 8 == 0
        x, top = left + index * advance, y - wobble
        for dx, dy, color in ((-2, 0, NIGHT), (2, 0, NIGHT), (0, -2, NIGHT), (0, 4, NIGHT), (0, 2, ORANGE)):
            big_glyph(character, x + dx, top + dy, color)
        big_glyph(character, x, top, GOLD)
