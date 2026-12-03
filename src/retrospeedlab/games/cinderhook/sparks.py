import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.codes import (
    ASH,
    EMBER,
    POP_CHAIN,
    POP_FUSE,
    POP_LIT,
    POP_SLOW,
    POP_SMASH,
    POP_SNAP,
    SMOKE,
    SPARK,
    SPLASH,
    STAR,
    STEAM,
)
from retrospeedlab.games.cinderhook.palette import (
    BONE,
    CYAN,
    FOG,
    GOLD,
    GREEN,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    SLATE,
    TEAL,
)
from retrospeedlab.games.cinderhook.sheet import FONT
from retrospeedlab.games.cinderhook.tuning import PARTICLE_SCALE, PLAYFIELD_TOP, POPUP_FRAMES, SCREEN_WIDTH
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import word

COLORS = {
    EMBER: (GOLD, ORANGE, RED),
    SPARK: (BONE, GOLD, ORANGE),
    ASH: (FOG, SLATE, SLATE),
    SMOKE: (FOG, SLATE, NIGHT),
    SPLASH: (BONE, CYAN, TEAL),
    STEAM: (BONE, FOG, SLATE),
}
STAR_COLORS = (PINK, GOLD, CYAN, GREEN, BONE, ORANGE)
PUFFS = frozenset({SMOKE, STEAM})
POPUP_TEXT = {
    POP_LIT: "LIT!",
    POP_FUSE: "+FUSE",
    POP_SNAP: "SNAP!",
    POP_SLOW: "TOO SLOW",
}
POPUP_COLORS = {
    POP_LIT: (GOLD, RED),
    POP_FUSE: (GOLD, NIGHT),
    POP_CHAIN: (CYAN, NIGHT),
    POP_SNAP: (ORANGE, NIGHT),
    POP_SMASH: (BONE, RED),
    POP_SLOW: (FOG, NIGHT),
}
RISE_EVERY = 3


def draw_particle(ram: bytes, slot: int, camera: int) -> None:
    base = at.PARTICLES + slot * at.PARTICLE_SIZE
    life = ram[base + at.PARTICLE_LIFE]
    if not life:
        return
    kind = ram[base + at.PARTICLE_KIND]
    x = word(ram, base + at.PARTICLE_X) // PARTICLE_SCALE - camera
    y = word(ram, base + at.PARTICLE_Y) // PARTICLE_SCALE + PLAYFIELD_TOP
    if kind == STAR:
        color = STAR_COLORS[slot % len(STAR_COLORS)] if life > 4 else SLATE
        pyxel.pset(x, y, color)
        pyxel.pset(x + 1, y, color if life > 8 else INK)
        return
    ramp = COLORS[kind]
    color = ramp[0] if life > 12 else ramp[1] if life > 5 else ramp[2]
    if kind in PUFFS:
        pyxel.circ(x, y, 1 + (20 - min(20, life)) // 6, color)
        return
    pyxel.pset(x, y, color)


def draw_particles(ram: bytes, camera: int) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        draw_particle(ram, slot, camera)


def popup_text(kind: int, value: int) -> str:
    if kind == POP_CHAIN:
        return f"CHAIN x{value}"
    if kind == POP_SMASH:
        return f"SMASH {value}!"
    return POPUP_TEXT[kind]


def draw_popups(ram: bytes, camera: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.POPUP_SIZE
        life = ram[base + at.POPUP_LIFE]
        if not life:
            continue
        kind = ram[base + at.POPUP_KIND]
        text = popup_text(kind, ram[base + at.POPUP_VALUE])
        width = text_width(text, 1)
        x = word(ram, base + at.POPUP_X) - camera - width // 2
        x = max(2, min(SCREEN_WIDTH - width - 2, x))
        y = ram[base + at.POPUP_Y] + PLAYFIELD_TOP - (POPUP_FRAMES - life) // RISE_EVERY
        write_shadowed(FONT, x, max(PLAYFIELD_TOP + 2, y), text, POPUP_COLORS[kind], 1)
