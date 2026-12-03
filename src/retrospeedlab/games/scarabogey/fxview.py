import math

import pyxel

from retrospeedlab.games.scarabogey.codes import BANK_POPUP, DUST, HOP_POPUP, LEAF, PENALTY_POPUP, SPARK, SPRAY
from retrospeedlab.games.scarabogey.layout import (
    PARTICLE_KIND,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_TIMER,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP,
    POPUP_TIMER,
    POPUP_X,
    POPUP_Y,
    TRAIL,
    TRAIL_AIR,
    TRAIL_COUNT,
    TRAIL_NEXT,
    TRAIL_SIZE,
    TRAIL_SLOTS,
    TRAIL_X,
    TRAIL_Y,
)
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, LIME, RED, SAND, SKY
from retrospeedlab.games.scarabogey.palette import LEAF as LEAF_COLOR
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.tuning import HUD_HEIGHT, PARTICLE_FRAMES, POPUP_FRAMES
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory, word

PARTICLE_COLORS = {
    DUST: (CREAM, SAND),
    SPRAY: (SKY, CREAM),
    LEAF: (LIME, LEAF_COLOR),
    SPARK: (GOLD, CREAM),
}
SPREAD = 2.39996
FLING = 0.7
POPUP_TEXT = {BANK_POPUP: ("BANK SHOT!", GOLD), PENALTY_POPUP: ("+1", RED), HOP_POPUP: ("HOP!", LIME)}
POPUP_RISE = 18


def draw_trail(ram: Memory, left: int, top: int) -> None:
    count = min(TRAIL_SLOTS, ram[TRAIL_COUNT])
    newest = ram[TRAIL_NEXT] % TRAIL_SLOTS
    for age in range(count):
        slot = (newest - 1 - age) % TRAIL_SLOTS
        base = TRAIL + slot * TRAIL_SIZE
        x = word(ram, base + TRAIL_X) + left
        y = word(ram, base + TRAIL_Y) - top + HUD_HEIGHT
        if ram[base + TRAIL_AIR]:
            pyxel.rect(x, y - 1, 2, 2, GOLD)
        elif age % 2 == 0:
            pyxel.pset(x, y, CREAM)


def draw_particles(ram: Memory, left: int, top: int) -> None:
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        timer = ram[base + PARTICLE_TIMER]
        kind = ram[base + PARTICLE_KIND]
        if not timer or kind not in PARTICLE_COLORS:
            continue
        age = PARTICLE_FRAMES - timer
        angle = slot * SPREAD
        reach = age * FLING * (1.6 if kind == SPRAY else 1.0)
        x = word(ram, base + PARTICLE_X) + left + math.cos(angle) * reach
        y = word(ram, base + PARTICLE_Y) - top + HUD_HEIGHT + math.sin(angle) * reach
        if kind == SPRAY:
            y -= reach * (1 - age / PARTICLE_FRAMES)
        first, second = PARTICLE_COLORS[kind]
        size = 2 if timer > PARTICLE_FRAMES // 2 else 1
        pyxel.rect(x, y, size, size, first if slot % 2 else second)


def draw_popup(ram: Memory, left: int, top: int) -> None:
    timer, kind = ram[POPUP_TIMER], ram[POPUP]
    if not timer or kind not in POPUP_TEXT:
        return
    text, color = POPUP_TEXT[kind]
    rise = (POPUP_FRAMES - timer) * POPUP_RISE // POPUP_FRAMES
    x = word(ram, POPUP_X) + left - text_width(text, 1) // 2
    y = word(ram, POPUP_Y) - top + HUD_HEIGHT - 14 - rise
    write_shadowed(FONT, x, y, text, (color, INK), 1)
