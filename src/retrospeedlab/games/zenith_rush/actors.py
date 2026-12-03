import pyxel

from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import signed_byte, signed_word
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.bullets import BULLET_BASES, bullet_x, bullet_y
from retrospeedlab.games.zenith_rush.codes import (
    BIG_BOOM,
    BOOM,
    NEEDLE,
    ORB,
    PELLET,
    PUFF,
    REFLECTED,
    SHOCKWAVE,
    TINK_MARK,
)
from retrospeedlab.games.zenith_rush.harm import SHOT_BASES
from retrospeedlab.games.zenith_rush.palette import CYAN, ORANGE, WHITE, YELLOW
from retrospeedlab.games.zenith_rush.sheet import FONT
from retrospeedlab.games.zenith_rush.sprites import animation, blit, blit_scaled
from retrospeedlab.games.zenith_rush.trig import cosine, sine
from retrospeedlab.games.zenith_rush.tuning import PARRY_GLOW_FRAMES, PARRY_RADIUS, SPARK_FRAMES

TILT_NAMES = ("Swiftlet", "Swiftlet bank left", "Swiftlet bank right")
BULLET_NAMES = {PELLET: "Pellet", ORB: "Orb", NEEDLE: "Needle", REFLECTED: "Reflected"}
SPARK_NAMES = {TINK_MARK: "Tink", PUFF: "Puff"}
BOOM_FRAMES = 3
PARRY_TEXT = "PARRY!"
POPUP_COLOURS = (WHITE, YELLOW, CYAN, ORANGE)
WAKE_DROP = 9
TAIL_LENGTH = 3
TAIL_SPACING = 2
CHAIN_DROP = 14
SHOCKWAVE_GROWTH = 2


def draw_ship(ram: bytes, frame: int) -> None:
    if ram[at.SAFETY] and frame % 4 < 2:
        return
    x, y = ram[at.SHIP_X], ram[at.SHIP_Y]
    blit(f"Wake {animation(frame * 2, 2)}", x, y + WAKE_DROP)
    blit(TILT_NAMES[ram[at.TILT]], x, y)
    if ram[at.CHAIN] >= 2:
        text = f"x{ram[at.CHAIN]}"
        colour = POPUP_COLOURS[frame // 4 % len(POPUP_COLOURS)]
        write_shadowed(FONT, x - text_width(text, 1) // 2, y + CHAIN_DROP, text, (colour, 1), 1)


def draw_parry(ram: bytes, frame: int) -> None:
    x, y = ram[at.SHIP_X], ram[at.SHIP_Y]
    glow = ram[at.PARRY_GLOW]
    if glow:
        pyxel.circb(x, y, PARRY_RADIUS + (PARRY_GLOW_FRAMES - glow) * 2, WHITE if glow % 2 else YELLOW)
    if not ram[at.PARRY_TIMER]:
        return
    pyxel.circb(x, y, PARRY_RADIUS, CYAN if frame % 2 else WHITE)
    for quarter in range(4):
        angle = quarter * 16 + frame * 3
        tick_x, tick_y = x + cosine(angle) * PARRY_RADIUS // 64, y + sine(angle) * PARRY_RADIUS // 64
        pyxel.rect(tick_x - 1, tick_y - 1, 3, 3, WHITE)


def draw_shots(ram: bytes, frame: int) -> None:
    name = f"Shot {animation(frame * 2, 2)}"
    for base in SHOT_BASES:
        if ram[base + at.SHOT_LIVE]:
            blit(name, ram[base + at.SHOT_X], ram[base + at.SHOT_Y])


def draw_comet_tail(ram: bytes, base: int, frame: int) -> None:
    x, y = bullet_x(ram, base), bullet_y(ram, base)
    vx, vy = signed_byte(ram, base + at.BULLET_VX), signed_byte(ram, base + at.BULLET_VY)
    for step in range(TAIL_LENGTH, 0, -1):
        tail_x, tail_y = x - vx * step * TAIL_SPACING // 16, y - vy * step * TAIL_SPACING // 16
        pyxel.circ(tail_x, tail_y, TAIL_LENGTH - step + 1, CYAN if (frame + step) % 2 else WHITE)


def draw_bullets(ram: bytes, frame: int) -> None:
    for base in BULLET_BASES:
        kind = ram[base + at.BULLET_KIND]
        if kind == REFLECTED:
            draw_comet_tail(ram, base, frame)
        if kind:
            name = BULLET_NAMES[kind]
            blit(f"{name} {animation(frame, 2)}", bullet_x(ram, base), bullet_y(ram, base))


def draw_spark(kind: int, x: int, y: int, age: int) -> None:
    if kind == SHOCKWAVE:
        pyxel.circb(x, y, age * SHOCKWAVE_GROWTH, WHITE if age % 2 else CYAN)
        pyxel.circb(x, y, age * SHOCKWAVE_GROWTH + 3, CYAN)
    elif kind in (BOOM, BIG_BOOM):
        name = f"Boom {min(BOOM_FRAMES, age * BOOM_FRAMES // SPARK_FRAMES + 1)}"
        blit_scaled(name, x, y, 2.0 if kind == BIG_BOOM else 1.0)
    elif kind in SPARK_NAMES:
        blit(f"{SPARK_NAMES[kind]} {age * 2 // SPARK_FRAMES + 1}", x, y)


def draw_sparks(ram: bytes) -> None:
    for slot in range(at.SPARK_SLOTS):
        base = at.SPARKS + slot * at.EFFECT_SIZE
        timer = ram[base + at.EFFECT_TIMER]
        if timer:
            x, y = signed_word(ram, base + at.EFFECT_X), ram[base + at.EFFECT_Y]
            draw_spark(ram[base + at.EFFECT_VALUE], x, y, SPARK_FRAMES - timer)


def draw_popups(ram: bytes, frame: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.EFFECT_SIZE
        if not ram[base + at.EFFECT_TIMER]:
            continue
        value = ram[base + at.EFFECT_VALUE]
        text = PARRY_TEXT if value == 0 else f"x{value}"
        colour = POPUP_COLOURS[(frame // 3 + slot) % len(POPUP_COLOURS)]
        x = signed_word(ram, base + at.EFFECT_X) - text_width(text, 1) // 2
        write_shadowed(
            FONT, max(0, min(250 - text_width(text, 1), x)), ram[base + at.EFFECT_Y] - 12, text, (colour, 1), 1
        )
