import pyxel

from retrospeedlab.games.goose_joust.draw import band, big_glyph, big_width, faded, glow, scaled_sprite, solid, sprite
from retrospeedlab.games.goose_joust.layout import FRAME, UNLOCKED
from retrospeedlab.games.goose_joust.palette import (
    BARK,
    BEAK,
    GOLD,
    INK,
    LEAF,
    MOSS,
    NIGHT,
    RED,
    ROSE,
    SKY,
    WATER,
    WHITE,
)
from retrospeedlab.games.goose_joust.props import cloud, reeds
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 19
HOOK = "TAP TO FLAP. LAND ON THEIR HEADS."
TITLE_INK = TitleInk(INK, WHITE, BEAK)
LOGO = "GOOSE JOUST"
LOGO_SCALE = 3
GOLD_FROM = len("GOOSE ")
HORIZON = 150
TENTS = ((14, 18), (54, 14), (100, 20), (150, 16), (196, 22), (236, 14))
BOB = 4
OUTLINE = ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 3), (3, 3), (2, 2))
GOOSE_X, GOOSE_Y = 76, 108
DRAKE_X, DRAKE_Y = 168, 118
EGGS = ((40, 160), (212, 162))


def draw_sky(frame: int) -> None:
    band(0, 40, SKY, 4)
    band(40, 100, WHITE, 4)
    band(100, HORIZON, ROSE, 0)
    glow(200, 118, 30, GOLD, 0.3)
    pyxel.circ(200, 118, 18, GOLD)
    pyxel.circ(200, 118, 13, WHITE)
    cloud((frame // 2) % 300 - 40, 92, 6, WHITE)


def draw_fair() -> None:
    for x, size in TENTS:
        pyxel.tri(x - size, HORIZON, x + size, HORIZON, x, HORIZON - size, RED)
        pyxel.tri(x - size // 3, HORIZON, x + size // 3, HORIZON, x, HORIZON - size, WHITE)
        pyxel.line(x, HORIZON - size, x, HORIZON - size - 6, BARK)
        pyxel.rect(x + 1, HORIZON - size - 6, 4, 3, GOLD)
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, 8, LEAF)
    pyxel.line(0, HORIZON, SCREEN_WIDTH, HORIZON, MOSS)


def draw_pond(frame: int) -> None:
    pyxel.rect(0, HORIZON + 8, SCREEN_WIDTH, SCREEN_HEIGHT - HORIZON - 8, WATER)
    faded(0.4)
    for row in range(HORIZON + 12, SCREEN_HEIGHT, 5):
        shift = (frame // 3 + row * 11) % 40
        for x in range(-40 + shift, SCREEN_WIDTH, 40):
            pyxel.line(x, row, x + 12, row, SKY)
    solid()
    for x in (6, 230):
        reeds(x, HORIZON + 14, 22, frame)


def draw_logo(frame: int) -> None:
    left = (SCREEN_WIDTH - big_width(LOGO, LOGO_SCALE)) // 2
    for index, character in enumerate(LOGO):
        hop = 2 if (frame // 5 - index) % 20 == 0 else 0
        x = left + index * 6 * LOGO_SCALE
        for dx, dy in OUTLINE:
            big_glyph(character, x + dx, LOGO_Y + dy - hop, INK, LOGO_SCALE)
        big_glyph(character, x, LOGO_Y - hop, GOLD if index >= GOLD_FROM else WHITE, LOGO_SCALE)


def draw_chase(frame: int) -> None:
    bob = swing(frame * 4, 256, BOB)
    flapping = frame // 8 % 2
    scaled_sprite("Goose flap" if flapping else "Goose glide", GOOSE_X, GOOSE_Y + bob, 2, False)
    drake = swing(frame * 4 + 90, 256, BOB)
    scaled_sprite("Drake up" if frame // 6 % 2 else "Drake down", DRAKE_X, DRAKE_Y + drake, 2, False)
    for x, y in EGGS:
        sprite("Egg", x, y, False)


def draw_title(ram: Memory) -> None:
    frame = ram[FRAME]
    pyxel.cls(NIGHT)
    draw_sky(frame)
    draw_fair()
    draw_pond(frame)
    draw_logo(frame)
    draw_chase(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[UNLOCKED]), frame, TITLE_INK)
