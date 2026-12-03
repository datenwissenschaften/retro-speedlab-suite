import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.areas import AREAS
from retrospeedlab.games.blinkwisp.draw import glow, scaled_sprite, solid_tile, sprite
from retrospeedlab.games.blinkwisp.palette import BONE, CYAN, DEEP, DUSK, GOLD, INK, MIST, ORANGE, ROSE, STONE, TEAL
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.blinkwisp.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import (
    ADVANCE,
    GLYPH_HEIGHT,
    GLYPH_WIDTH,
    cell,
    glyph_index,
    text_width,
    write,
    write_centered,
)
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

LOGO = "BLINKWISP"
LOGO_SCALE = 3
NUMBER = 2
HOOK = "THROW THE LIGHT. BECOME THE LIGHT."
TITLE_INK = TitleInk(BONE, INK, GOLD)
HERO_SCALE = 2
SHADOW = (BONE, INK)
SPLIT_TOP = 110
SPLIT_GAP = 12
BLINK_EVERY = 32
FLOOR_TOP = 168
ORBIT_DEGREES = 360 / 128


def logo_glyph(character: str, x: int, y: int, color: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    pyxel.pal(1, color)
    offset = (LOGO_SCALE - 1) * GLYPH_WIDTH // 2, (LOGO_SCALE - 1) * GLYPH_HEIGHT // 2
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, LOGO_SCALE)
    pyxel.pal()


def draw_logo(frame: int) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        x = left + index * advance
        bob = 1 if (frame // 6 + index) % 9 == 0 else 0
        logo_glyph(character, x + 2, LOGO_Y + 3, DEEP)
        logo_glyph(character, x, LOGO_Y - bob, CYAN if index % 2 else TEAL)


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    for x in range(0, SCREEN_WIDTH, TILE):
        solid_tile("Floor", x, FLOOR_TOP)
        solid_tile("Wall face", x, FLOOR_TOP + TILE)
    draw_logo(frame)
    for x in (32, 208):
        glow(x + 8, 160, 26, ORANGE, 0.18)
        sprite("Brazier", x, 152, False)
        sprite(f"Flame {(frame // 5 + x) % 3 + 1}", x, 143, False)
    scaled_sprite(f"Nell down{' step' if frame // 8 % 2 else ''}", 120, FLOOR_TOP - 16, HERO_SCALE, 0)
    angle = frame * ORBIT_DEGREES
    wx, wy = 128 + int(44 * pyxel.cos(angle)), 126 + int(14 * pyxel.sin(angle))
    glow(wx, wy, 14, DEEP, 0.3)
    scaled_sprite(f"Wisp {frame // 4 % 3 + 1}", wx - 4, wy - 4, HERO_SCALE, 0)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def draw_intro(ram: bytes) -> None:
    area = ram[at.AREA]
    plan = AREAS[area]
    pyxel.cls(INK)
    write_centered(FONT, 70, f"AREA {area + 1}", (GOLD, DUSK), 2)
    write_centered(FONT, 96, plan.name, (CYAN, DEEP), 2)
    write_centered(FONT, 132, plan.hint, (MIST, INK), 1)
    frame = ram[at.FRAME]
    sprite(f"Wisp {frame // 4 % 3 + 1}", 124, 160 + (frame // 8 % 2), False)
    write_centered(FONT, 210, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STONE, INK), 1)


def draw_clear(ram: bytes) -> None:
    top = PLAYFIELD_TOP + 70
    pyxel.dither(0.7)
    pyxel.rect(0, top - 10, SCREEN_WIDTH, 64, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, "AREA CLEAR!", (GOLD, INK), 2)
    write_centered(FONT, top + 24, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (BONE, INK), 1)
    write_centered(FONT, top + 36, f"BEST CHAIN x{ram[at.BEST_CHAIN]}", (ROSE, INK), 1)


def split_line(ram: bytes, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.AREA_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 40, y, f"{index + 1} {AREAS[index].name}", MIST, 1)
    text = stopwatch(frames)
    write(FONT, 216 - text_width(text, 1), y, text, BONE, 1)


def draw_win(ram: bytes) -> None:
    pyxel.cls(INK)
    frame = ram[at.FRAME]
    write_centered(FONT, 24, "THE KEEP IS LIT", (GOLD, DUSK), 2)
    write_centered(FONT, 44, "NELL PUTS THE WISP IN HER POCKET.", (MIST, INK), 1)
    write_centered(FONT, 58, stopwatch(triple(ram, at.TIMER)), (CYAN, DEEP), 2)
    write_centered(FONT, 82, f"SCORE {triple(ram, at.SCORE):07d}", (BONE, INK), 1)
    write_centered(FONT, 94, f"BEST CHAIN x{ram[at.BEST_CHAIN]}   FALLS {ram[at.DEATHS]}", (ROSE, INK), 1)
    for index in range(len(AREAS)):
        split_line(ram, index)
    sprite(f"Nell down{' step' if frame // 10 % 2 else ''}", 120, 196, False)
    sprite(f"Wisp {frame // 4 % 3 + 1}", 126, 184, False)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 224, "PRESS ENTER", (BONE, INK), 1)
