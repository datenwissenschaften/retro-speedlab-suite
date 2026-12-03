import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.draw import glow, recolor, sprite, tile
from retrospeedlab.games.counterfall.palette import (
    BONE,
    CLEAR_KEY,
    CYAN,
    FOG,
    GOLD,
    INK,
    NIGHT,
    ORANGE,
    RED,
    STEEL,
    TEAL,
)
from retrospeedlab.games.counterfall.sheet import FONT, spot
from retrospeedlab.games.counterfall.themes import THEMES, Theme
from retrospeedlab.games.counterfall.tuning import PLAYFIELD_TOP, SCREEN_WIDTH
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
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

LOGO = "COUNTERFALL"
LOGO_SCALE = 3
BLINK_EVERY = 32
NUMBER = 6
HOOK = "SHE CANNOT JUMP. SHE CAN FALL UP."
TITLE_INK = TitleInk(BONE, NIGHT, GOLD)
FLOOR_Y = 184
CEILING_Y = 100
TITLE_CYCLE = 120
HERO_SCALE = 2
KIT_HALF = 12
FALL_SPEED = 4
FALL_SPAN = FLOOR_Y - CEILING_Y - 2 * KIT_HALF
KIT_X, BALLAST_X = 70, 168
SPLIT_TOP = 116
INTRO_CEILING = 40
INTRO_FLOOR = 176
SPLIT_GAP = 11


def logo_glyph(character: str, x: int, y: int, color: int, upside_down: bool) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    pyxel.pal(1, color)
    offset = (LOGO_SCALE - 1) * GLYPH_WIDTH // 2, (LOGO_SCALE - 1) * GLYPH_HEIGHT // 2
    height = -GLYPH_HEIGHT if upside_down else GLYPH_HEIGHT
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, height, 0, 0, LOGO_SCALE)
    pyxel.pal()


def draw_logo(frame: int) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        x = left + index * advance
        lower = index >= len("COUNTER")
        drop = (frame // 3 + index * 5) % 40 == 0
        y = LOGO_Y + (6 if lower else 0) + (1 if drop else 0)
        logo_glyph(character, x + 2, y + 3, NIGHT, False)
        logo_glyph(character, x, y, ORANGE if lower else CYAN, False)


def big(name: str, center: tuple[int, int], upside_down: bool) -> None:
    placement = spot(name)
    height = -placement.height if upside_down else placement.height
    x, y = center[0] - placement.width // 2, center[1] - placement.height // 2
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, height, CLEAR_KEY, 0, HERO_SCALE)


def title_kit(frame: int) -> None:
    phase = frame % TITLE_CYCLE
    rising = phase >= TITLE_CYCLE // 2
    travel = min(FALL_SPAN, phase % (TITLE_CYCLE // 2) * FALL_SPEED)
    low, high = FLOOR_Y - KIT_HALF, CEILING_Y + KIT_HALF
    y = low - travel if rising else high + travel
    x = KIT_X + phase // 2
    for ghost in range(1, 5):
        pyxel.dither(0.5 - ghost * 0.1)
        big("Kit fall", (x - ghost * 4, y + (ghost * 8 if rising else -ghost * 8)), rising)
    pyxel.dither(1.0)
    big("Kit fall" if travel < FALL_SPAN else "Kit stand", (x, y), rising)
    weight = min(FALL_SPAN, max(0, phase % (TITLE_CYCLE // 2) - 4) * FALL_SPEED)
    big("Ballast", (BALLAST_X, low - weight if rising else high + weight), rising)


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    for x in range(0, SCREEN_WIDTH, 8):
        tile("Wall A", x, FLOOR_Y)
        tile("Wall B", x, CEILING_Y - 8)
    pyxel.line(0, FLOOR_Y, SCREEN_WIDTH, FLOOR_Y, CYAN)
    pyxel.line(0, CEILING_Y - 1, SCREEN_WIDTH, CEILING_Y - 1, TEAL)
    draw_logo(frame)
    title_kit(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def themed_strip(theme: Theme, y: int, edge_y: int) -> None:
    recolor(theme.wall)
    for x in range(0, SCREEN_WIDTH, 8):
        tile("Wall A" if x % 16 else "Wall B", x, y)
    pyxel.pal()
    pyxel.line(0, edge_y, SCREEN_WIDTH, edge_y, theme.edge)


def draw_intro(ram: bytes) -> None:
    area = ram[at.AREA]
    plan = AREAS[area]
    theme = THEMES[area]
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    themed_strip(theme, INTRO_CEILING - 8, INTRO_CEILING - 1)
    themed_strip(theme, INTRO_FLOOR, INTRO_FLOOR)
    write_centered(FONT, 58, f"AREA {area + 1} OF {len(AREAS)}", (GOLD, NIGHT), 1)
    write_centered(FONT, 80, plan.name, (theme.edge, NIGHT), 2)
    write_centered(FONT, 112, plan.hint, (FOG, INK), 1)
    sprite("Kit stand", 84, INTRO_CEILING, frame // 20 % 2 == 0, True, 0)
    sprite("Ballast", 156, INTRO_FLOOR - 16, False, False, 0)
    write_centered(FONT, 200, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STEEL, INK), 1)
    write_centered(FONT, 212, f"DEATHS {word(ram, at.DEATHS)}", (STEEL, INK), 1)


def clear_panel(ram: bytes, heading: str, note: str) -> None:
    top = PLAYFIELD_TOP + 64
    pyxel.dither(0.75)
    pyxel.rect(0, top - 12, SCREEN_WIDTH, 70, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, heading, (GOLD, NIGHT), 2)
    write_centered(FONT, top + 26, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (BONE, INK), 1)
    write_centered(FONT, top + 38, note, (RED, INK), 1)


def draw_clear(ram: bytes) -> None:
    area = ram[at.AREA]
    clear_panel(ram, f"{AREAS[area].name} CLEAR", f"DEATHS HERE {ram[at.AREA_DEATHS + area]}")


def split_line(ram: bytes, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.AREA_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 34, y, f"{index + 1} {AREAS[index].name}", THEMES[index].edge, 1)
    text = stopwatch(frames)
    write(FONT, 222 - text_width(text, 1), y, text, BONE, 1)
    write(FONT, 160, y, f"x{ram[at.AREA_DEATHS + index]}", RED, 1)


def draw_win(ram: bytes) -> None:
    pyxel.cls(INK)
    frame = ram[at.FRAME]
    write_centered(FONT, 18, "THE CROWN HANGS TRUE", (GOLD, NIGHT), 2)
    write_centered(FONT, 46, stopwatch(triple(ram, at.TIMER)), (CYAN, NIGHT), 2)
    write_centered(FONT, 76, f"DEATHS {word(ram, at.DEATHS)}   FLIPS {word(ram, at.FLIPS)}", (BONE, INK), 1)
    write_centered(FONT, 96, "AREA             DEATHS    SPLIT", (STEEL, INK), 1)
    for index in range(len(AREAS)):
        split_line(ram, index)
    sprite("Kit stand", 124, 196, False, frame // 60 % 2 == 1, 0)
    glow(128, 202, 12, ORANGE, 0.2)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 226, "PRESS ENTER", (RED, INK), 1)
