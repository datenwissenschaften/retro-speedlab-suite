import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.arena import draw_flame
from retrospeedlab.games.embercairn.codes import INTRO
from retrospeedlab.games.embercairn.draw import big_sprite, glow, recolor, solid_tile, sprite
from retrospeedlab.games.embercairn.nights import LAST_NIGHT, NIGHTS
from retrospeedlab.games.embercairn.palette import BONE, DUSK, EMBER, FLAME, INK, MIST, PEAT, PLUM, SLATE
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.ring import UNIT, cosine, sine
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.embercairn.tuning import SCREEN_WIDTH, TILE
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

NUMBER = 13
HOOK = "HER FIRE CIRCLES THE CAIRN, NOT HER."
TITLE_INK = TitleInk(BONE, INK, FLAME)
LOGO = "EMBERCAIRN"
LOGO_SCALE = 3
BLINK_EVERY = 32
BAND_TOP = 176
SPLIT_TOP = 90
SPLIT_GAP = 10
SCENE = (128, 134)
SCENE_RADIUS = 44
SCENE_FLAMES = 5
HERO_SCALE = 2
SMUDGE_PATH = ((28, 138), (222, 126), (52, 168), (200, 170))
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 8, 6, 240, 164
HEARTH_Y = 184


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
        bob = 1 if (frame // 6 + index) % 13 == 0 else 0
        logo_glyph(character, x + 2, LOGO_Y + 3, PEAT)
        logo_glyph(character, x, LOGO_Y - bob, FLAME if index < 5 else BONE)


def draw_band(theme: int) -> None:
    recolor(THEMES[theme].ground)
    for x in range(0, SCREEN_WIDTH, TILE):
        solid_tile("Ground", x, BAND_TOP)
        solid_tile("Ground tufted", x, BAND_TOP + TILE)
        solid_tile("Ground", x, BAND_TOP + TILE * 2)
        solid_tile("Ground", x, BAND_TOP + TILE * 3)
    pyxel.pal()


def draw_scene(frame: int) -> None:
    x, y = SCENE
    glow(x, y, 52, EMBER, 0.05)
    big_sprite("Cairn", x - 8, y - 12, HERO_SCALE)
    for index in range(SCENE_FLAMES):
        turn = frame * 3 + index * 256 // SCENE_FLAMES
        draw_flame(x + cosine(turn) * SCENE_RADIUS // UNIT, y + sine(turn) * SCENE_RADIUS // (UNIT * 2) - 4, frame)
    big_sprite("Wick side", x + 58, y - 16 - frame // 20 % 2, HERO_SCALE)
    for index, (sx, sy) in enumerate(SMUDGE_PATH):
        sprite("Smudge" if (frame // 10 + index) % 2 else "Smudge squish", sx, sy - 16, sx > x)


def draw_title(ram: Memory) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    draw_band(0)
    draw_logo(frame)
    draw_scene(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def draw_warmth_line(ram: Memory, y: int) -> None:
    count = ram[at.MAX_WARMTH]
    left = (SCREEN_WIDTH - count * 10) // 2
    full = ram[at.MODE] == INTRO
    for index in range(count):
        sprite("Warmth" if full or index < ram[at.WARMTH] else "No warmth", left + index * 10, y, False)


def goal_line(plan: NightPlan) -> str:
    if plan.boss is None:
        return f"BANK {plan.quota} EMBERS AT THE HEARTH"
    if not plan.quota:
        return f"{plan.boss.name} RISES AT ONCE"
    return f"BANK {plan.quota} EMBERS TO CALL {plan.boss.name}"


def draw_intro(ram: Memory) -> None:
    plan = night_plan(ram)
    accent = THEMES[plan.theme].accent
    pyxel.cls(INK)
    draw_band(plan.theme)
    tag = "THE FINALE" if ram[at.NIGHT] == LAST_NIGHT else f"NIGHT {ram[at.NIGHT] + 1} OF {LAST_NIGHT}"
    write_centered(FONT, 44, tag, (FLAME, DUSK), 2)
    write_centered(FONT, 70, plan.name, (accent, INK), 2)
    write_centered(FONT, 100, goal_line(plan), (BONE, INK), 1)
    write_centered(FONT, 114, plan.hint, (MIST, INK), 1)
    draw_warmth_line(ram, 128)
    if ram[at.SNUFFS]:
        write_centered(FONT, 142, f"SNUFFED {ram[at.SNUFFS]} TIMES", (PLUM, INK), 1)
    write_centered(FONT, 156, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, INK), 1)


def draw_clear(ram: Memory) -> None:
    plan = night_plan(ram)
    top = 80
    pyxel.dither(0.75)
    pyxel.rect(0, top - 10, SCREEN_WIDTH, 58, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, "NIGHT CLEAR!", (FLAME, INK), 2)
    name = plan.boss.name if plan.boss is not None else plan.name
    write_centered(FONT, top + 22, f"{name} BURNS", (BONE, INK), 1)
    write_centered(FONT, top + 34, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (MIST, INK), 1)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.NIGHT_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 40, y, f"{index + 1} {NIGHTS[index].name}", MIST, 1)
    text = stopwatch(frames)
    write(FONT, 216 - text_width(text, 1), y, text, BONE, 1)


def draw_win(ram: Memory) -> None:
    pyxel.cls(INK)
    frame = ram[at.FRAME]
    draw_band(0)
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, INK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, PEAT)
    write_centered(FONT, 14, "DAWN OVER THE FELLS", (FLAME, PEAT), 2)
    write_centered(FONT, 36, stopwatch(triple(ram, at.TIMER)), (BONE, PEAT), 2)
    stats = f"EMBERS {word(ram, at.TOTAL)}  FOES {word(ram, at.KILLS)}  PICKS {ram[at.RANK]}"
    write_centered(FONT, 60, stats, (MIST, INK), 1)
    write_centered(FONT, 72, f"SNUFFED {ram[at.SNUFFS]} TIMES", (PLUM if ram[at.SNUFFS] else MIST, INK), 1)
    for index in range(len(NIGHTS)):
        split_line(ram, index)
    glow(128, HEARTH_Y + 8, 16, FLAME, 0.12)
    sprite("Hearth", 104, HEARTH_Y, frame // 10 % 2 == 1)
    sprite("Wick down", 136, HEARTH_Y - frame // 12 % 2, False)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 224, "PRESS ENTER", (BONE, INK), 1)
