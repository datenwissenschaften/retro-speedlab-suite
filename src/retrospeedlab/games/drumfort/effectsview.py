import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import (
    BIG_BOOM,
    BOOM,
    CALL_POP,
    COG_POP,
    DUST,
    LOCK_POP,
    PUFF,
    RING,
    SHARD,
    SPIN_POP,
    TINK,
)
from retrospeedlab.games.drumfort.grid import lane_foot
from retrospeedlab.games.drumfort.palette import CREAM, GOLD, NIGHT, ORANGE, RUST, SKY
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.shots import SHOT_BASES
from retrospeedlab.games.drumfort.sprites import blit, blit_scaled
from retrospeedlab.games.drumfort.tuning import FLYER_FRAMES, SPARK_FRAMES, ZAP_FRAMES
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import word

SHOT_RISE = 13
ZAP_RISE = 14
ZAP_STEP = 6
ZAP_JITTER = 5
SPARK_NAMES = {PUFF: "Puff", TINK: "Tink", SHARD: "Shard", DUST: "Dust"}
BOOM_FRAMES = 3
COUNTER_X, COUNTER_Y = 11, 12
POPUP_COLOURS = {COG_POP: (GOLD, NIGHT), SPIN_POP: (ORANGE, NIGHT), CALL_POP: (SKY, NIGHT), LOCK_POP: (RUST, NIGHT)}
SCREEN_EDGE = 250
RING_GROWTH = 2


def draw_shots(ram: bytes) -> None:
    for base in SHOT_BASES:
        if ram[base + at.SHOT_KIND]:
            blit("Cork", word(ram, base + at.SHOT_X), lane_foot(ram[base + at.SHOT_LANE]) - SHOT_RISE)


def draw_zap(start: int, end: int, y: int, age: int) -> None:
    jitter = ZAP_JITTER * 2 + 1
    points = [(x, y + (x * 7 + age * 13) % jitter - ZAP_JITTER) for x in range(start, end, ZAP_STEP)]
    points.append((end, y))
    colour = CREAM if age % 2 else SKY
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        pyxel.line(x1, y1, x2, y2, colour)
        pyxel.line(x1, y1 + 1, x2, y2 + 1, SKY)
    pyxel.circ(end, y, max(0, 3 - age * 3 // ZAP_FRAMES), CREAM)


def draw_zaps(ram: bytes) -> None:
    for slot in range(at.ZAP_SLOTS):
        base = at.ZAPS + slot * at.ZAP_SIZE
        timer = ram[base + at.ZAP_TIMER]
        if timer:
            y = lane_foot(ram[base + at.ZAP_LANE]) - ZAP_RISE
            draw_zap(ram[base + at.ZAP_FROM], ram[base + at.ZAP_TO], y, ZAP_FRAMES - timer)


def draw_spark(kind: int, x: int, y: int, age: int) -> None:
    if kind in (BOOM, BIG_BOOM):
        name = f"Boom {min(BOOM_FRAMES, age * BOOM_FRAMES // SPARK_FRAMES + 1)}"
        blit_scaled(name, x, y, 2.0 if kind == BIG_BOOM else 1.0)
    elif kind == RING:
        pyxel.circb(x, y, age * RING_GROWTH, CREAM if age % 2 else GOLD)
        pyxel.circb(x, y, age * RING_GROWTH + 4, ORANGE)
    else:
        blit(f"{SPARK_NAMES[kind]} {age * 2 // SPARK_FRAMES + 1}", x, y)


def draw_sparks(ram: bytes) -> None:
    for slot in range(at.SPARK_SLOTS):
        base = at.SPARKS + slot * at.EFFECT_SIZE
        timer = ram[base + at.EFFECT_TIMER]
        if timer:
            x, y = ram[base + at.EFFECT_X], ram[base + at.EFFECT_Y]
            draw_spark(ram[base + at.EFFECT_STYLE], x, y, SPARK_FRAMES - timer)


def popup_text(style: int, value: int) -> str:
    if style == SPIN_POP:
        return f"SPIN +{value}"
    if style == CALL_POP:
        return f"EARLY CALL +{value}"
    if style == LOCK_POP:
        return "BREACH!"
    return f"+{value}"


def draw_popups(ram: bytes, frame: int) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.EFFECT_SIZE
        if not ram[base + at.EFFECT_TIMER]:
            continue
        style = ram[base + at.EFFECT_STYLE]
        text = popup_text(style, ram[base + at.EFFECT_VALUE])
        colours = (CREAM, NIGHT) if style == SPIN_POP and frame % 6 < 3 else POPUP_COLOURS[style]
        x = max(1, min(SCREEN_EDGE - text_width(text, 1), ram[base + at.EFFECT_X] - text_width(text, 1) // 2))
        write_shadowed(FONT, x, ram[base + at.EFFECT_Y], text, colours, 1)


def draw_flyers(ram: bytes) -> None:
    for slot in range(at.FLYER_SLOTS):
        base = at.FLYERS + slot * at.EFFECT_SIZE
        timer = ram[base + at.EFFECT_TIMER]
        if timer:
            x, y = ram[base + at.EFFECT_X], ram[base + at.EFFECT_Y]
            done = FLYER_FRAMES - timer
            blit("Mini cog", x + (COUNTER_X - x) * done // FLYER_FRAMES, y + (COUNTER_Y - y) * done // FLYER_FRAMES)
