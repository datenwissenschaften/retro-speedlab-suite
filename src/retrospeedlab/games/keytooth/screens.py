import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.draw import glow, recolor, solid_tile, sprite
from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.palette import BONE, BRASS, DUSK, GOLD, INK, MIST, RED, ROSE, RUST, STONE
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.keytooth.stage import floor_plan
from retrospeedlab.games.keytooth.themes import THEMES
from retrospeedlab.games.keytooth.tuning import MAX_TEETH, PLAYFIELD_TOP, SCREEN_WIDTH, TILE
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
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 12
HOOK = "DOORS COST TEETH. SPEND THEM WELL."
TITLE_INK = TitleInk(BONE, DUSK, GOLD)
LOGO = "KEYTOOTH"
LOGO_SCALE = 3
BLINK_EVERY = 32
FLOOR_TOP = 176
TITLE_FLOOR_TOP = 168
SPLIT_TOP = 92
SPLIT_GAP = 10
TINE_SCALE = 3
TINE_CENTER = (128, 126)
TEETH_STEP = 3
DOOR_COLUMNS = (2, 13)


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
        bob = 1 if (frame // 6 + index) % 11 == 0 else 0
        logo_glyph(character, x + 2, LOGO_Y + 3, RUST)
        logo_glyph(character, x, LOGO_Y - bob, GOLD if index < 3 else BONE)


def draw_big_tine(frame: int) -> None:
    x, y = TINE_CENTER
    glow(x, y, 21, GOLD, 0.12)
    lift = frame // 20 % 2
    pyxel.blt(x - 8, y - 8 - lift, 0, 0, 0, 16, 16, 1, 0, TINE_SCALE)
    for index in range(MAX_TEETH):
        length = 3 if index % 2 == 0 else 2
        top = y + (index + 1) * TINE_SCALE - lift
        pyxel.rect(x + 6, top, length * TINE_SCALE, TINE_SCALE - 1, GOLD if index % 2 else BRASS)


def draw_floor_band(theme: int, top: int) -> None:
    look = THEMES[theme]
    for x in range(0, SCREEN_WIDTH, TILE):
        recolor(look.floor)
        solid_tile("Floor", x, top)
        pyxel.pal()
        recolor(look.wall)
        solid_tile("Wall", x, top + TILE)
        pyxel.pal()
    for column in DOOR_COLUMNS:
        solid_tile("Keyhole", column * TILE, top)


def draw_title(ram: Memory) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    draw_floor_band(0, TITLE_FLOOR_TOP)
    draw_logo(frame)
    draw_big_tine(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def draw_teeth_line(ram: Memory, y: int) -> None:
    left = (SCREEN_WIDTH - MAX_TEETH * 10) // 2
    for index in range(MAX_TEETH):
        sprite("Tooth" if index < ram[at.TEETH] else "Socket", left + index * 10, y, False)


def draw_intro(ram: Memory) -> None:
    plan = floor_plan(ram)
    accent = THEMES[plan.theme].accent
    pyxel.cls(INK)
    draw_floor_band(plan.theme, FLOOR_TOP)
    write_centered(FONT, 54, f"FLOOR {ram[at.DEPTH] + 1} OF {len(FLOORS)}", (GOLD, DUSK), 2)
    write_centered(FONT, 80, plan.name, (accent, INK), 2)
    write_centered(FONT, 112, plan.hint, (MIST, INK), 1)
    draw_teeth_line(ram, 134)
    write_centered(FONT, 150, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STONE, INK), 1)


def draw_clear(ram: Memory) -> None:
    top = PLAYFIELD_TOP + 64
    pyxel.dither(0.75)
    pyxel.rect(0, top - 10, SCREEN_WIDTH, 66, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, "FLOOR CLEAR!", (GOLD, INK), 2)
    write_centered(FONT, top + 24, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (BONE, INK), 1)
    draw_teeth_line(ram, top + 38)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.FLOOR_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 40, y, f"{index + 1} {FLOORS[index].name}", MIST, 1)
    text = stopwatch(frames)
    write(FONT, 216 - text_width(text, 1), y, text, BONE, 1)


def draw_win(ram: Memory) -> None:
    pyxel.cls(INK)
    frame = ram[at.FRAME]
    write_centered(FONT, 16, "THE KEEP IS OPEN", (GOLD, DUSK), 2)
    write_centered(FONT, 38, stopwatch(triple(ram, at.TIMER)), (BONE, RUST), 2)
    stats = f"TEETH {ram[at.TEETH]}  DOORS {ram[at.DOORS]}  FOES {word(ram, at.KILLS)}"
    write_centered(FONT, 62, stats, (ROSE, INK), 1)
    write_centered(FONT, 74, f"SHATTERED {ram[at.SHATTERS]} TIMES", (RED if ram[at.SHATTERS] else MIST, INK), 1)
    for index in range(len(FLOORS)):
        split_line(ram, index)
    glow(128, 162, 14, GOLD, 0.15)
    sprite("Tine bite" if frame // 20 % 2 else "Tine down", 120, 152 - frame // 10 % 2, False)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 224, "PRESS ENTER", (BONE, INK), 1)
