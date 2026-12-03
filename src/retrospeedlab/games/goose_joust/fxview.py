import pyxel

from retrospeedlab.games.goose_joust.breeds import BREEDS
from retrospeedlab.games.goose_joust.codes import CAUGHT_POPUP, CHAIN_POPUP, DROPLET, DUST, FEATHER, FLEE, STAR
from retrospeedlab.games.goose_joust.draw import faded, solid, tinted, wrapped_sprite
from retrospeedlab.games.goose_joust.layout import (
    EFFECT_KIND,
    EFFECT_SIZE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    PARTICLE_SLOTS,
    PARTICLES,
    POPUP_SLOTS,
    POPUPS,
)
from retrospeedlab.games.goose_joust.palette import BEAK, GOLD, INK, MIST, ROSE, SKY, WHITE
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import PARTICLE_FRAMES
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory

POINT_STEP = 5
LOW_NIBBLE = 0x0F
FIREWORK_COLORS = (GOLD, WHITE, ROSE, SKY, BEAK)
FIREWORK_RAYS = 8


def feather(x: int, y: int, age: int, value: int) -> None:
    index = value >> 4
    sway = swing(age * 6 + index * 50, 256, 4)
    fx, fy = x + sway + (index - 2) * age // 6, y + age // 3 - max(0, 8 - age) // 2
    pyxel.line(fx, fy, fx + 2, fy - 1, value & LOW_NIBBLE)
    pyxel.pset(fx + 1, fy + 1, INK if value & LOW_NIBBLE == WHITE else WHITE)


def droplet(x: int, y: int, age: int, value: int) -> None:
    spread = value - 256 if value > 127 else value
    pyxel.pset(x + spread * age // 10, y - age * (16 - age) // 12, WHITE)


def dust(x: int, y: int, age: int, value: int) -> None:
    spread = value - 256 if value > 127 else value
    faded(1.0 - age / PARTICLE_FRAMES)
    pyxel.circ(x + spread * age // 12, y - 1 - age // 8, 1 + age // 10, MIST)
    solid()


def flee(x: int, y: int, age: int, value: int) -> None:
    flipped = bool(value >> 7)
    name = BREEDS[value & 0x7F].name.capitalize()
    look = f"{name} up" if age // 4 % 2 else f"{name} down"
    faded(1.0 - age / PARTICLE_FRAMES)
    tinted(MIST)
    wrapped_sprite(look, x - 8 + (-age if flipped else age) * 2, y - 16 - age * 3, flipped)
    pyxel.pal()
    solid()


def star(x: int, y: int, age: int, value: int) -> None:
    color = FIREWORK_COLORS[value % len(FIREWORK_COLORS)]
    for ray in range(FIREWORK_RAYS):
        angle = ray * 256 // FIREWORK_RAYS
        reach = age * 2
        pyxel.pset(x + swing(angle + 64, 256, reach), y + swing(angle, 256, reach) + age // 4, color)


PAINTERS = {FEATHER: feather, DROPLET: droplet, DUST: dust, FLEE: flee, STAR: star}


def draw_particles(ram: Memory) -> None:
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * EFFECT_SIZE
        timer, kind = ram[base + EFFECT_TIMER], ram[base + EFFECT_KIND]
        if timer and kind in PAINTERS:
            age = PARTICLE_FRAMES - timer
            PAINTERS[kind](ram[base + EFFECT_X], ram[base + EFFECT_Y], age, ram[base + EFFECT_VALUE])


def popup_text(kind: int, value: int) -> tuple[str, int]:
    if kind == CAUGHT_POPUP:
        return f"CATCH +{value * POINT_STEP}", GOLD
    if kind == CHAIN_POPUP:
        return f"COMBO +{value * POINT_STEP}", BEAK
    return f"+{value * POINT_STEP}", WHITE


def draw_popups(ram: Memory) -> None:
    for slot in range(POPUP_SLOTS):
        base = POPUPS + slot * EFFECT_SIZE
        if not ram[base + EFFECT_TIMER]:
            continue
        text, color = popup_text(ram[base + EFFECT_KIND], ram[base + EFFECT_VALUE])
        x = max(1, min(255 - text_width(text, 1), ram[base + EFFECT_X] - text_width(text, 1) // 2))
        write_shadowed(FONT, x, ram[base + EFFECT_Y], text, (color, INK), 1)
