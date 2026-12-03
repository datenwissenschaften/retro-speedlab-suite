import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.body import DIRECTIONS
from retrospeedlab.games.keytooth.codes import (
    CHIP,
    DUST,
    EMBER,
    GLINT,
    LOCKJAW,
    LOCKJAW_UP,
    MITE,
    PEEPER,
    SHACKLE,
    SHATTER,
    SPARK,
)
from retrospeedlab.games.keytooth.draw import faded, glow, shadow, solid, sprite, tinted
from retrospeedlab.games.keytooth.effects import FREE, GAIN, LOSS, SHIELD
from retrospeedlab.games.keytooth.foes import LEAP_FRAMES, LEAPING, awake, foe_base, foe_point, living, warning
from retrospeedlab.games.keytooth.harm import hero_point
from retrospeedlab.games.keytooth.palette import BONE, BRASS, CYAN, DUSK, GOLD, INK, MIST, ORANGE, RED, ROSE, STONE
from retrospeedlab.games.keytooth.pickups import loose_bases
from retrospeedlab.games.keytooth.pins import pin_bases, pin_point
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.keytooth.tine import bite_point, bite_reach, biting
from retrospeedlab.games.keytooth.tuning import BITE_FRAMES, MAX_TEETH, SPARK_FRAMES
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory

HALF = 8
TINE_LIFT = 10
SHAFT_LEFT, SHAFT_RIGHT = 6, 10
TOOTH_TOP = 9
BLINK_EVERY = 4
STRIDE_BOB = 6
GHOSTS = (6, 12)
GHOST_ALPHA = 0.35
HOP_HEIGHT = 10
CORNERS = ((-1, -1), (1, -1), (-1, 1), (1, 1))
JAW_TEETH = (-4, 0, 4)
POPUPS = {LOSS: ("-1", RED), GAIN: ("+1", GOLD), SHIELD: ("GUARD", CYAN), FREE: ("FREE", ROSE)}
FOE_NAMES = {MITE: "Mite", SHACKLE: "Shackle", PEEPER: "Peeper", LOCKJAW: "Lockjaw", LOCKJAW_UP: "Lockjaw"}


def tine_look(ram: Memory) -> tuple[str, bool]:
    dx, dy = DIRECTIONS[ram[at.FACING]]
    if ram[at.KNOCK_TIMER]:
        return "Tine hurt", dx < 0
    if dy < 0 and not dx:
        return "Tine up", False
    if biting(ram):
        return "Tine bite", dx < 0
    return ("Tine side" if dx else "Tine down"), dx < 0


def draw_teeth(teeth: int, x: int, y: int, flipped: bool) -> None:
    for index in range(MAX_TEETH):
        row = y + TOOTH_TOP + index
        if index >= teeth:
            pyxel.pset(x + (SHAFT_LEFT - 1 if flipped else SHAFT_RIGHT), row, DUSK)
            continue
        length = 3 if index % 2 == 0 else 2
        left = x + SHAFT_LEFT - length if flipped else x + SHAFT_RIGHT
        pyxel.rect(left, row, length, 1, GOLD if index % 2 else BRASS)
        pyxel.pset(left if flipped else left + length - 1, row, INK)


def draw_key(ram: Memory, name: str, x: int, y: int, flipped: bool) -> None:
    sprite(name, x, y, flipped)
    draw_teeth(ram[at.TEETH], x, y, flipped)


def draw_bite(ram: Memory, top: int) -> None:
    if not biting(ram):
        return
    x, y = bite_point(ram)
    y += top
    age = BITE_FRAMES - ram[at.BITE_TIMER]
    gap = max(1, bite_reach(ram)[1] - age * 2)
    for offset in JAW_TEETH:
        tooth = x + offset
        pyxel.tri(tooth - 2, y - gap - 4, tooth + 2, y - gap - 4, tooth, y - gap, BONE)
        pyxel.tri(tooth - 2, y + gap + 4, tooth + 2, y + gap + 4, tooth, y + gap, BONE)


def draw_tine(ram: Memory, top: int) -> None:
    if ram[at.MODE] == SHATTER:
        return
    x, y = hero_point(ram)
    name, flipped = tine_look(ram)
    left, upper = x - HALF, top + y - TINE_LIFT
    shadow(x, top + y + 6, 10, INK)
    if ram[at.DASH_TIMER]:
        dx, dy = DIRECTIONS[ram[at.FACING]]
        faded(GHOST_ALPHA)
        for gap in GHOSTS:
            draw_key(ram, name, left - dx * gap, upper - dy * gap, flipped)
        solid()
    if ram[at.INVULNERABLE] and not ram[at.DASH_TIMER] and ram[at.FRAME] // BLINK_EVERY % 2:
        return
    lift = 1 if ram[at.STRIDE] // STRIDE_BOB % 2 else 0
    draw_key(ram, name, left, upper - lift, flipped)
    if ram[at.GUARDED]:
        pyxel.circb(x, top + y - 3, 11, GOLD if ram[at.FRAME] // 8 % 2 else BRASS)
    draw_bite(ram, top)


def foe_lift(ram: Memory, slot: int) -> int:
    base = foe_base(slot)
    if ram[base + at.FOE_KIND] != SHACKLE or ram[base + at.FOE_STATE] != LEAPING:
        return 0
    progress = LEAP_FRAMES - ram[base + at.FOE_TIMER]
    return HOP_HEIGHT * progress * (LEAP_FRAMES - progress) * 4 // (LEAP_FRAMES * LEAP_FRAMES)


def foe_name(ram: Memory, slot: int) -> str:
    kind, frame = ram[foe_base(slot) + at.FOE_KIND], ram[at.FRAME]
    if kind == MITE:
        return "Mite step" if frame // 8 % 2 else "Mite"
    if kind in (LOCKJAW, LOCKJAW_UP):
        return "Lockjaw shut" if frame // 6 % 2 else "Lockjaw open"
    return FOE_NAMES[kind]


def foe_colors(ram: Memory, slot: int) -> None:
    base = foe_base(slot)
    if ram[base + at.FOE_FLASH] and ram[at.FRAME] % 2:
        tinted(BONE)
    elif not awake(ram, slot):
        tinted(STONE)
    elif warning(ram, slot) and ram[at.FRAME] // 3 % 2:
        pyxel.pal(CYAN, RED)


def draw_foe(ram: Memory, slot: int, top: int) -> None:
    x, y = foe_point(ram, slot)
    shadow(x, top + y + 6, 12, INK)
    if not awake(ram, slot):
        faded(0.5 + 0.5 * (ram[at.FRAME] % 2))
    foe_colors(ram, slot)
    sprite(foe_name(ram, slot), x - HALF, top + y - HALF - foe_lift(ram, slot), False)
    pyxel.pal()
    solid()


def draw_foes(ram: Memory, top: int) -> None:
    for slot in living(ram):
        draw_foe(ram, slot, top)


def draw_pins(ram: Memory, top: int) -> None:
    for base in pin_bases():
        if not ram[base + at.PIN_LIFE]:
            continue
        x, y = pin_point(ram, base)
        glow(x, top + y, 4, RED, 0.3)
        pyxel.rect(x - 1, top + y - 1, 3, 3, MIST)
        pyxel.pset(x, top + y, BONE)


def draw_loose(ram: Memory, top: int) -> None:
    for base in loose_bases():
        if ram[base + at.LOOSE_LIFE]:
            lift = ram[at.FRAME] // 10 % 2
            glow(ram[base + at.LOOSE_X], top + ram[base + at.LOOSE_Y], 6, GOLD, 0.25)
            sprite("Tooth", ram[base + at.LOOSE_X] - 4, top + ram[base + at.LOOSE_Y] - 4 - lift, False)


def draw_spark(kind: int, x: int, y: int, age: int, corner: int) -> None:
    dx, dy = CORNERS[corner % len(CORNERS)]
    drift_x, drift_y = x + dx * age // 2, y + dy * age // 2
    if kind == SPARK:
        size = max(1, 5 - age // 3)
        pyxel.line(x - size, y, x + size, y, GOLD)
        pyxel.line(x, y - size, x, y + size, BONE)
    elif kind == CHIP:
        pyxel.rect(drift_x, drift_y + age * age // 24, 2, 2, GOLD if age % 4 < 2 else BRASS)
    elif kind == DUST:
        faded(1 - age / SPARK_FRAMES)
        pyxel.circ(drift_x, drift_y, 2 + age // 4, MIST)
        solid()
    elif kind == GLINT:
        pyxel.pset(drift_x, drift_y, BONE)
        pyxel.pset(drift_x + 1, drift_y, GOLD)
    elif kind == EMBER:
        pyxel.circ(drift_x, drift_y, max(1, 4 - age // 4), ORANGE if age % 4 < 2 else RED)


def draw_sparks(ram: Memory, top: int) -> None:
    for slot in range(at.SPARK_SLOTS):
        base = at.SPARKS + slot * at.EFFECT_SIZE
        if ram[base + at.EFFECT_TIMER]:
            age = SPARK_FRAMES - ram[base + at.EFFECT_TIMER]
            kind, corner = ram[base + at.EFFECT_KIND], ram[base + at.EFFECT_VALUE]
            draw_spark(kind, ram[base + at.EFFECT_X], top + ram[base + at.EFFECT_Y], age, corner)


def draw_popups(ram: Memory, top: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.EFFECT_SIZE
        if ram[base + at.EFFECT_TIMER] and ram[base + at.EFFECT_KIND] in POPUPS:
            text, color = POPUPS[ram[base + at.EFFECT_KIND]]
            x = ram[base + at.EFFECT_X] - text_width(text, 1) // 2
            write_shadowed(FONT, x, top + ram[base + at.EFFECT_Y], text, (color, INK), 1)
