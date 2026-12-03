import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep.codes import MIDNIGHT, PLAY
from retrospeedlab.games.duskstep.draw import label, sprite
from retrospeedlab.games.duskstep.fox import layer, on_rail
from retrospeedlab.games.duskstep.palette import CREAM, DUSK, INK, LEAF, MOON, NIGHT, ROSE, STONE, SUN
from retrospeedlab.games.duskstep.sheet import FONT
from retrospeedlab.games.duskstep.stage import cleared, in_endless, route_index, route_name
from retrospeedlab.games.duskstep.tuning import (
    BAND_HEIGHT,
    BAND_TOPS,
    HINT_TOP,
    HUD_HEIGHT,
    MOST_COMBO,
    MOST_LIVES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

TEXT_Y = 4
PIPS_X, PIP_STEP, PIP_WIDTH = 112, 5, 4
SPEED_X = 84
HEARTS_X, HEART_STEP = 158, 9
SHOWN_LIMIT = 9999
CLOCK_X = 206
HINT_Y = HINT_TOP + 6
TAG_WIDTH = 58
BAND_NAMES = ("NOON", "MIDNIGHT")
BLINK = 8
JUMP_LESSON = "X: JUMP. HOLD IT TO JUMP HIGHER"
STEP_LESSON = "Z: STEP BETWEEN NOON AND MIDNIGHT"


def draw_combo(ram: Memory) -> None:
    label(SPEED_X, TEXT_Y, "PACE", STONE, 1)
    rail = on_rail(ram) and ram[at.FRAME] // 4 % 2
    for index in range(MOST_COMBO):
        filled = index < ram[at.COMBO]
        color = SUN if rail else (LEAF if ram[at.COMBO] >= MOST_COMBO else CREAM) if filled else NIGHT
        height = 3 + index // 2
        pyxel.rect(PIPS_X + index * PIP_STEP, TEXT_Y + 7 - height, PIP_WIDTH, height, color)


def draw_hearts(ram: Memory) -> None:
    for index in range(MOST_LIVES):
        x = HEARTS_X + index * HEART_STEP
        if index < ram[at.LIVES]:
            sprite("Heart", x, TEXT_Y)
        else:
            pyxel.rectb(x + 1, TEXT_Y + 1, 5, 4, NIGHT)


def draw_tags(ram: Memory) -> None:
    here = layer(ram)
    for band, name in enumerate(BAND_NAMES):
        top = BAND_TOPS[band]
        active = band == here
        color = (MOON if band == MIDNIGHT else SUN) if active else STONE
        pyxel.rect(0, top, TAG_WIDTH if band == MIDNIGHT else TAG_WIDTH - 20, 9, INK)
        label(2, top + 1, name, color, 1)
        if active:
            pyxel.rectb(0, top, SCREEN_WIDTH, BAND_HEIGHT, color)


def lesson(ram: Memory) -> str | None:
    if in_endless(ram) or route_index(ram) or ram[at.MODE] != PLAY:
        return None
    if not word(ram, at.JUMPS):
        return JUMP_LESSON
    return None if word(ram, at.SWAPS) else STEP_LESSON


def draw_strip(ram: Memory) -> None:
    pyxel.rect(0, HINT_TOP, SCREEN_WIDTH, SCREEN_HEIGHT - HINT_TOP, INK)
    pyxel.line(0, HINT_TOP, SCREEN_WIDTH - 1, HINT_TOP, DUSK)
    taught = lesson(ram)
    if taught is not None:
        draw_card(FONT, HINT_Y, taught, (INK, SUN))
        return
    blocked = ram[at.BLOCKED_TIMER] and ram[at.FRAME] // (BLINK // 2) % 2
    text = "NO ROOM THERE!" if blocked else route_name(ram)
    label((SCREEN_WIDTH - len(text) * 6) // 2, HINT_Y, text, ROSE if blocked else MOON, 1)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    pyxel.line(0, HUD_HEIGHT - 1, SCREEN_WIDTH - 1, HUD_HEIGHT - 1, DUSK)
    if in_endless(ram):
        label(4, TEXT_Y, f"ENDLESS {min(SHOWN_LIMIT, cleared(ram))}", MOON, 1)
    draw_combo(ram)
    draw_hearts(ram)
    label(CLOCK_X, TEXT_Y, stopwatch(triple(ram, at.TIMER)), CREAM, 1)
    draw_tags(ram)
    draw_strip(ram)
