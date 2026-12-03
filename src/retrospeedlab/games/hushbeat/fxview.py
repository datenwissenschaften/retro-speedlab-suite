import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.codes import (
    CLOSE_POP,
    CONFETTI,
    DUST,
    GLINT,
    HIDDEN_POP,
    LOOT_POP,
    SMOKE,
    SPARK,
    TRIP_POP,
)
from retrospeedlab.games.hushbeat.effects import POPUP_FRAMES
from retrospeedlab.games.hushbeat.palette import BONE, CYAN, DUSK, FOG, GOLD, INK, LIME, ORANGE, PINK, RED, SLATE
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.tuning import PARTICLE_SCALE
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory, word

PARTICLE_COLORS = {
    DUST: (FOG, SLATE),
    SPARK: (GOLD, ORANGE),
    GLINT: (BONE, GOLD),
    SMOKE: (FOG, DUSK),
}
CONFETTI_COLORS = (RED, GOLD, LIME, CYAN, PINK, BONE)
POPUP_TEXT = {
    TRIP_POP: ("TRIP!", RED),
    CLOSE_POP: ("CLOSE!", PINK),
    HIDDEN_POP: ("HIDDEN", CYAN),
    LOOT_POP: ("+LOOT", GOLD),
}
POPUP_RISE = 3
SMOKE_GROWTH = 6


def particle_color(kind: int, life: int, slot: int) -> int:
    if kind == CONFETTI:
        return CONFETTI_COLORS[slot % len(CONFETTI_COLORS)]
    bright, dim = PARTICLE_COLORS[kind]
    return bright if life > 8 else dim


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        life = ram[base + at.PARTICLE_LIFE]
        if not life:
            continue
        kind = ram[base + at.PARTICLE_KIND]
        x = word(ram, base + at.PARTICLE_X) // PARTICLE_SCALE
        y = word(ram, base + at.PARTICLE_Y) // PARTICLE_SCALE
        color = particle_color(kind, life, slot)
        if kind == SMOKE:
            pyxel.circ(x, y, max(1, (24 - life) // SMOKE_GROWTH), color)
        elif kind == GLINT and life > 10:
            pyxel.line(x - 1, y, x + 1, y, color)
            pyxel.line(x, y - 1, x, y + 1, color)
        elif kind == CONFETTI:
            pyxel.rect(x, y, 2, 1 + slot % 2, color)
        else:
            pyxel.pset(x, y, color)


def draw_popups(ram: Memory) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.POPUP_SIZE
        life = ram[base + at.POPUP_LIFE]
        if not life:
            continue
        text, color = POPUP_TEXT[ram[base + at.POPUP_KIND]]
        x = ram[base + at.POPUP_X] - text_width(text, 1) // 2
        y = ram[base + at.POPUP_Y] - (POPUP_FRAMES - life) // POPUP_RISE
        write_shadowed(FONT, max(1, min(255 - text_width(text, 1), x)), y, text, (color, INK), 1)
