import pyxel

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write_centered, write_shadowed
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.boss import boss_of, phase_of
from retrospeedlab.games.zenith_rush.codes import ENTERING, FIGHTING
from retrospeedlab.games.zenith_rush.course import cleared, endless_on
from retrospeedlab.games.zenith_rush.palette import (
    CRIMSON,
    CYAN,
    DUSK,
    NAVY,
    ORANGE,
    SILVER,
    STEEL,
    VOID,
    WHITE,
    YELLOW,
)
from retrospeedlab.games.zenith_rush.sheet import FONT
from retrospeedlab.games.zenith_rush.ship import scroll_speed
from retrospeedlab.games.zenith_rush.sprites import blit
from retrospeedlab.games.zenith_rush.tuning import CHAIN_SCROLL, CHAIN_SCROLL_CAP, SCROLL_BASE

BAR_HEIGHT = 11
LIFE_GAP = 9
MAX_LIVES_SHOWN = 5
METER_X, METER_TOP, METER_BOTTOM, METER_WIDTH = 249, 24, 216, 4
BOSS_BAR_X, BOSS_BAR_Y, BOSS_BAR_WIDTH, BOSS_BAR_HEIGHT = 96, 15, 148, 5
CHAIN_TOP = 26
SHADOW = (WHITE, NAVY)
SPEED_RANGE = CHAIN_SCROLL * CHAIN_SCROLL_CAP
LESSON_Y = 226
FIRE_LESSON_FRAMES = 300
PARRY_LESSON_END = 2400


def draw_top_bar(ram: bytes) -> None:
    pyxel.rect(0, 0, 256, BAR_HEIGHT, VOID)
    pyxel.line(0, BAR_HEIGHT, 255, BAR_HEIGHT, DUSK)
    write_shadowed(FONT, 3, 2, f"{triple(ram, at.SCORE):07d}", SHADOW, 1)
    centre = f"ENDLESS {cleared(ram)} CLEARED" if endless_on(ram) else stopwatch(triple(ram, at.SPLIT))
    write_shadowed(FONT, 128 - text_width(centre, 1) // 2, 2, centre, (YELLOW, NAVY), 1)
    for index in range(min(MAX_LIVES_SHOWN, ram[at.LIVES])):
        blit("Life", 250 - index * LIFE_GAP, 5)
    ready = not ram[at.PARRY_COOLDOWN]
    pyxel.circb(196, 5, 3, CYAN if ready else STEEL)
    pyxel.pset(196, 5, WHITE if ready else STEEL)


def meter_colour(fraction: float) -> int:
    if fraction >= 1.0:
        return WHITE
    return ORANGE if fraction > 0.66 else YELLOW if fraction > 0.33 else CYAN


def draw_rush_meter(ram: bytes, frame: int) -> None:
    fraction = (scroll_speed(ram) - SCROLL_BASE) / SPEED_RANGE
    height = METER_BOTTOM - METER_TOP
    filled = round(height * fraction)
    pyxel.rect(METER_X - 1, METER_TOP - 1, METER_WIDTH + 2, height + 2, NAVY)
    colour = meter_colour(fraction) if fraction < 1.0 or frame % 4 < 2 else ORANGE
    pyxel.rect(METER_X, METER_BOTTOM - filled, METER_WIDTH, filled, colour)
    for tick in range(METER_TOP, METER_BOTTOM, height // 4):
        pyxel.pset(METER_X - 2, tick, STEEL)


def draw_chain(ram: bytes, frame: int) -> None:
    chain = ram[at.CHAIN]
    if chain < 2:
        return
    colour = (YELLOW, ORANGE, WHITE)[frame // 3 % 3] if chain >= CHAIN_SCROLL_CAP else WHITE
    write_shadowed(FONT, 4, CHAIN_TOP, f"{chain}", (colour, NAVY), 2)
    write_shadowed(FONT, 4, CHAIN_TOP + 16, "CHAIN", (CYAN, NAVY), 1)
    pyxel.rect(4, CHAIN_TOP + 25, ram[at.CHAIN_TIMER] // 3, 2, CYAN)


def draw_boss_bar(ram: bytes) -> None:
    if ram[at.BOSS_STATE] not in (ENTERING, FIGHTING):
        return
    boss = boss_of(ram)
    filled = BOSS_BAR_WIDTH * word(ram, at.BOSS_HP) // boss.hp
    colour = SILVER if ram[at.BOSS_STATE] == FIGHTING and phase_of(ram).armored else CRIMSON
    write_shadowed(
        FONT, BOSS_BAR_X - text_width(boss.name.upper(), 1) - 4, BOSS_BAR_Y - 1, boss.name.upper(), SHADOW, 1
    )
    pyxel.rect(BOSS_BAR_X - 1, BOSS_BAR_Y - 1, BOSS_BAR_WIDTH + 2, BOSS_BAR_HEIGHT + 2, NAVY)
    pyxel.rect(BOSS_BAR_X, BOSS_BAR_Y, filled, BOSS_BAR_HEIGHT, colour)


def draw_banner(ram: bytes, frame: int) -> None:
    if not ram[at.BANNER] or frame % 16 < 4:
        return
    pyxel.rect(0, 92, 256, 40, VOID)
    pyxel.line(0, 92, 255, 92, CRIMSON)
    pyxel.line(0, 131, 255, 131, CRIMSON)
    write_centered(FONT, 98, "WARNING", (CRIMSON, NAVY), 2)
    write_centered(FONT, 118, boss_of(ram).name.upper(), SHADOW, 1)


def draw_hud(ram: bytes, frame: int) -> None:
    draw_top_bar(ram)
    draw_rush_meter(ram, frame)
    draw_chain(ram, frame)
    draw_boss_bar(ram)
    draw_banner(ram, frame)
    draw_lesson(ram)


def lesson(ram: bytes) -> str:
    split = triple(ram, at.SPLIT)
    if split < FIRE_LESSON_FRAMES:
        return "Z: FIRE. HOLD IT FOR RAPID FIRE"
    if split < PARRY_LESSON_END and not word(ram, at.PARRIES):
        return "X: PARRY. MEET A SHOT, SEND IT BACK"
    return ""


def draw_lesson(ram: bytes) -> None:
    if endless_on(ram) or ram[at.LEVEL]:
        return
    text = lesson(ram)
    if text:
        draw_card(FONT, LESSON_Y, text, (WHITE, VOID))
