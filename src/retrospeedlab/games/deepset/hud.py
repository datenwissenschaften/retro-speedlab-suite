import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.codes import DYING, POP_COMBO, POP_GNAW, POP_HEAL, POP_SET, POP_SMASH
from retrospeedlab.games.deepset.depths import current_depth, in_nest
from retrospeedlab.games.deepset.draw import tile
from retrospeedlab.games.deepset.endless import cleared, in_endless
from retrospeedlab.games.deepset.palette import ASH, BONE, GOLD, INK, NIGHT, ORANGE, RED, SKY, STONE, UMBER
from retrospeedlab.games.deepset.plans import PLANS
from retrospeedlab.games.deepset.sheet import FONT
from retrospeedlab.games.deepset.themes import THEMES
from retrospeedlab.games.deepset.tuning import (
    BANNER_FRAMES,
    COMBO_HEAL,
    MAX_AMMO,
    MAX_HP,
    PLAYFIELD_TOP,
    POPUP_FRAMES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import triple, word

ROW_ONE, ROW_TWO = 2, 11
LEFT_EDGE, RIGHT_EDGE = 4, 252
HEART_STEP, PIP_STEP = 8, 5
PIPS_LEFT = 42
SKULL_LEFT = 92
COMBO_LEFT = 126
BANNER_HEIGHT = 28
GAUGE_X = 251
GAUGE_TOP, GAUGE_BOTTOM = PLAYFIELD_TOP + 6, SCREEN_HEIGHT - 6
BANNER_TOP = 96
SLIDE = 10
SLIDE_STEP = 26
BIG_COMBO = 5
LIVES_GAP = 10
LESSON_Y = PLAYFIELD_TOP + 14
POPUP_TEXT = {POP_SET: ("SET!", GOLD), POP_HEAL: ("+1 HEART", RED), POP_SMASH: ("SMASH", SKY), POP_GNAW: ("GNAW!", RED)}


def right_text(y: int, label: str, value: str) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, STONE, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, BONE, 1)


def draw_vitals(ram: bytes) -> None:
    for index in range(MAX_HP):
        tile("Heart" if index < ram[at.HP] else "Heart empty", LEFT_EDGE + index * HEART_STEP, ROW_TWO)
    for index in range(MAX_AMMO):
        tile("Pip" if index < ram[at.AMMO] else "Pip empty", PIPS_LEFT + index * PIP_STEP, ROW_TWO)
    tile("Skull", SKULL_LEFT, ROW_TWO)
    write(FONT, SKULL_LEFT + 9, ROW_TWO, f"{word(ram, at.DEATHS)}", RED if ram[at.MODE] == DYING else BONE, 1)
    combo = ram[at.COMBO]
    if combo > 1:
        write(FONT, COMBO_LEFT, ROW_TWO, f"COMBO x{combo}", GOLD if combo >= BIG_COMBO else ORANGE, 1)


def draw_gauge(ram: bytes) -> None:
    if in_nest(ram):
        return
    depth = current_depth(ram)
    span = GAUGE_BOTTOM - GAUGE_TOP
    pyxel.line(GAUGE_X, GAUGE_TOP, GAUGE_X, GAUGE_BOTTOM, NIGHT)
    for _, y in depth.lanterns:
        pyxel.pset(GAUGE_X - 1, GAUGE_TOP + y * span // depth.height, GOLD)
    reached = GAUGE_TOP + min(depth.height, hero_pixel(ram)[1]) * span // depth.height
    pyxel.line(GAUGE_X, GAUGE_TOP, GAUGE_X, reached, THEMES[ram[at.DEPTH]].glow)
    pyxel.rect(GAUGE_X - 2, reached - 1, 5, 3, BONE)


def draw_endless_title(ram: bytes) -> None:
    label = f"ENDLESS {cleared(ram)}"
    write(FONT, LEFT_EDGE, ROW_ONE, label, GOLD, 1)
    lives_left = LEFT_EDGE + text_width(label, 1) + LIVES_GAP
    write(FONT, lives_left, ROW_ONE, "LIVES", STONE, 1)
    write(FONT, lives_left + text_width("LIVES ", 1), ROW_ONE, f"{ram[at.ENDLESS_LIVES]}", RED, 1)


def draw_hud(ram: bytes) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    theme = THEMES[ram[at.DEPTH]]
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, theme.glow)
    if in_endless(ram):
        draw_endless_title(ram)
    else:
        depth = ram[at.DEPTH]
        write(FONT, LEFT_EDGE, ROW_ONE, f"D{depth + 1}", GOLD, 1)
        write(FONT, LEFT_EDGE + 18, ROW_ONE, PLANS[depth].name, theme.edge, 1)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)))
    right_text(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)))
    draw_vitals(ram)


def popup_text(kind: int, value: int) -> tuple[str, int]:
    if kind == POP_COMBO:
        return f"x{value}", GOLD if value >= BIG_COMBO else ORANGE
    return POPUP_TEXT[kind]


def draw_popups(ram: bytes, camera: int, frame: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.POPUP_SIZE
        life = ram[base + at.POPUP_LIFE]
        if not life:
            continue
        text, color = popup_text(ram[base + at.POPUP_KIND], ram[base + at.POPUP_VALUE])
        if life < POPUP_FRAMES // 4 and frame % 2:
            continue
        scale = 2 if ram[base + at.POPUP_KIND] == POP_COMBO and ram[base + at.POPUP_VALUE] >= BIG_COMBO else 1
        x = ram[base + at.POPUP_X] - text_width(text, scale) // 2
        y = PLAYFIELD_TOP + word(ram, base + at.POPUP_Y) - camera
        write_shadowed(FONT, max(2, min(SCREEN_WIDTH - text_width(text, scale) - 2, x)), y, text, (color, INK), scale)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def draw_banner(ram: bytes) -> None:
    left = ram[at.BANNER]
    if not left:
        return
    offset = banner_offset(left)
    combo = ram[at.BANNER_VALUE]
    pyxel.dither(0.7)
    pyxel.rect(offset, BANNER_TOP, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    pyxel.dither(1.0)
    pyxel.line(offset, BANNER_TOP, offset + SCREEN_WIDTH, BANNER_TOP, GOLD)
    bottom = BANNER_TOP + BANNER_HEIGHT - 1
    pyxel.line(offset, bottom, offset + SCREEN_WIDTH, bottom, UMBER)
    text = f"COMBO {combo}!"
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(text, 2)) // 2, BANNER_TOP + 4, text, (GOLD, INK), 2)
    note = "+1 HEART" if combo >= COMBO_HEAL else "LANDED CLEAN"
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(note, 1)) // 2, BANNER_TOP + 19, note, (ASH, INK), 1)


def lesson(ram: bytes) -> str:
    if not word(ram, at.SHOTS):
        return "X JUMPS. X IN THE AIR FIRES MORTAR."
    if not word(ram, at.PAVES):
        return "MORTAR SETS ON SPIKES. STAND ON IT."
    return ""


def draw_lesson(ram: bytes) -> None:
    text = lesson(ram)
    if in_endless(ram) or ram[at.DEPTH] or not text:
        return
    draw_card(FONT, LESSON_Y, text, (BONE, INK))
