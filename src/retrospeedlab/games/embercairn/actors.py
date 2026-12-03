import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.codes import (
    BANKED,
    CINDER,
    DROWSE,
    GAIN,
    GLINT,
    LOSS,
    LURCHER,
    SMOKE,
    SMUDGE,
    SNUFF,
    SPARK,
)
from retrospeedlab.games.embercairn.draw import faded, glow, shadow, solid, sprite, tinted
from retrospeedlab.games.embercairn.embers import ember_bases
from retrospeedlab.games.embercairn.foes import LEAPING, foe_bases
from retrospeedlab.games.embercairn.harm import hero_point
from retrospeedlab.games.embercairn.motion import DIRECTIONS, point_at
from retrospeedlab.games.embercairn.palette import BLOOD, BONE, EMBER, FLAME, INK, MIST, SLATE
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.tuning import SPARK_FRAMES
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory

HALF = 8
LIFT = 10
BLINK_EVERY = 4
STRIDE_BOB = 6
GHOSTS = (7, 14)
GHOST_ALPHA = 0.35
FADING_LIFE = 40
CORNERS = ((-1, -1), (1, -1), (-1, 1), (1, 1))
FOE_LOOKS = {
    SMUDGE: ("Smudge", "Smudge squish"),
    LURCHER: ("Lurcher", "Lurcher leap"),
    DROWSE: ("Drowse", "Drowse step"),
}
FOE_SHADOWS = {SMUDGE: 10, LURCHER: 10, DROWSE: 14}


def wick_look(ram: Memory) -> tuple[str, bool]:
    dx, dy = DIRECTIONS[ram[at.FACING] % len(DIRECTIONS)]
    if ram[at.KNOCK_TIMER]:
        return "Wick hurt", dx < 0
    if dy < 0 and not dx:
        return "Wick up", False
    return ("Wick side" if dx else "Wick down"), dx < 0


def draw_wick(ram: Memory, top: int) -> None:
    if ram[at.MODE] == SNUFF:
        return
    x, y = hero_point(ram)
    name, flipped = wick_look(ram)
    left, upper = x - HALF, top + y - LIFT
    shadow(x, top + y + 6, 10, INK)
    if ram[at.CARRIED]:
        glow(x + (-5 if flipped else 5), top + y - 8, 4 + min(6, ram[at.CARRIED] // 3), FLAME, 0.2)
    if ram[at.DASH_TIMER]:
        dx, dy = DIRECTIONS[ram[at.FACING] % len(DIRECTIONS)]
        faded(GHOST_ALPHA)
        for gap in GHOSTS:
            sprite(name, left - dx * gap, upper - dy * gap, flipped)
        solid()
    if ram[at.INVULNERABLE] and not ram[at.DASH_TIMER] and ram[at.FRAME] // BLINK_EVERY % 2:
        return
    lift = 1 if ram[at.STRIDE_STEP] // STRIDE_BOB % 2 else 0
    sprite(name, left, upper - lift, flipped)


def foe_name(ram: Memory, base: int) -> str:
    kind = ram[base]
    still, moving = FOE_LOOKS[kind]
    if kind == LURCHER:
        return moving if ram[base + at.FOE_DIR] & LEAPING else still
    return moving if (ram[at.FRAME] // 10 + base) % 2 else still


def draw_foes(ram: Memory, top: int) -> None:
    for base in foe_bases():
        kind = ram[base]
        if kind not in FOE_LOOKS:
            continue
        x, y = point_at(ram, base + at.FOE_X)
        shadow(x, top + y + 6, FOE_SHADOWS[kind], INK)
        if ram[base + at.FOE_FLASH] and ram[at.FRAME] % 2:
            tinted(BONE)
        sprite(foe_name(ram, base), x - HALF, top + y - LIFT, x < hero_point(ram)[0])
        pyxel.pal()


def draw_embers(ram: Memory, top: int) -> None:
    for base in ember_bases():
        life = ram[base + at.EMBER_LIFE]
        if not life or (life < FADING_LIFE and ram[at.FRAME] // BLINK_EVERY % 2):
            continue
        x, y = ram[base + at.EMBER_X], top + ram[base + at.EMBER_Y]
        lift = (ram[at.FRAME] // 8 + base) % 2
        glow(x, y, 3 + min(4, ram[base + at.EMBER_VALUE]), EMBER, 0.3)
        sprite("Ember", x - 4, y - 5 - lift, False)


def draw_spark(kind: int, x: int, y: int, age: int, corner: int) -> None:
    dx, dy = CORNERS[corner % len(CORNERS)]
    drift_x, drift_y = x + dx * age // 2, y + dy * age // 2
    if kind == SPARK:
        size = max(1, 5 - age // 3)
        pyxel.line(x - size, y, x + size, y, FLAME)
        pyxel.line(x, y - size, x, y + size, BONE)
    elif kind == CINDER:
        pyxel.rect(drift_x, drift_y + age * age // 24, 2, 2, FLAME if age % 4 < 2 else EMBER)
    elif kind == SMOKE:
        faded(1 - age / SPARK_FRAMES)
        pyxel.circ(x, y - age // 2, 2 + age // 3, SLATE)
        solid()
    elif kind == GLINT:
        pyxel.pset(drift_x, drift_y - age // 2, BONE)
        pyxel.pset(drift_x + 1, drift_y - age // 2, FLAME)


def draw_sparks(ram: Memory, top: int) -> None:
    for slot in range(at.SPARK_SLOTS):
        base = at.SPARKS + slot * at.EFFECT_SIZE
        if ram[base + at.EFFECT_TIMER]:
            age = SPARK_FRAMES - ram[base + at.EFFECT_TIMER]
            kind, corner = ram[base + at.EFFECT_KIND], ram[base + at.EFFECT_VALUE]
            draw_spark(kind, ram[base + at.EFFECT_X], top + ram[base + at.EFFECT_Y], age, corner)


def popup_text(kind: int, value: int) -> tuple[str, int]:
    if kind == BANKED:
        return f"+{value} BANKED", FLAME
    if kind == GAIN:
        return f"+{value}", FLAME
    if kind == LOSS:
        return f"-{value}", BLOOD
    return "", MIST


def draw_popups(ram: Memory, top: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.EFFECT_SIZE
        if ram[base + at.EFFECT_TIMER]:
            text, color = popup_text(ram[base + at.EFFECT_KIND], ram[base + at.EFFECT_VALUE])
            x = ram[base + at.EFFECT_X] - text_width(text, 1) // 2
            write_shadowed(
                FONT, max(2, min(254 - text_width(text, 1), x)), top + ram[base + at.EFFECT_Y], text, (color, INK), 1
            )
