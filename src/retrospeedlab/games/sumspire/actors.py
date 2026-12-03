import pyxel

from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.sumspire.codes import (
    CRUMB,
    DUST,
    EVEN,
    FLIER,
    GAIN,
    HOPPER,
    KING,
    KING_GAIN,
    MINION,
    NEAR_MISS,
    RING,
    SITTER,
    STAR,
    TOO_STRONG,
    WALKER,
    WARDEN,
)
from retrospeedlab.games.sumspire.draw import centered, short_number, sprite, sprite_scaled
from retrospeedlab.games.sumspire.feast import power_of
from retrospeedlab.games.sumspire.foes import foe_value, living, sprite_size
from retrospeedlab.games.sumspire.glub import Glub
from retrospeedlab.games.sumspire.king import FLEE, GONE, KING_WIDTH, load_king
from retrospeedlab.games.sumspire.layout import (
    FOE_DIRECTION,
    FOE_HOME,
    FOE_KIND,
    FOE_NEAR,
    FOE_X,
    FOE_Y,
    FRAME,
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_STYLE,
    POPUP_TIMER,
    POPUP_VALUE,
    POPUP_X,
    POPUP_Y,
    POPUPS,
    SPARK_KIND,
    SPARK_SIZE,
    SPARK_SLOTS,
    SPARK_TIMER,
    SPARK_X,
    SPARK_Y,
    SPARKS,
    SWALLOW_KIND,
    SWALLOW_SIZE,
    SWALLOW_SLOTS,
    SWALLOW_TIMER,
    SWALLOW_X,
    SWALLOW_Y,
    SWALLOWS,
)
from retrospeedlab.games.sumspire.palette import GOLD, LIME, MINT, ORANGE, RED, WHITE
from retrospeedlab.games.sumspire.tuning import PLAYFIELD_TOP, SPARK_FRAMES, SWALLOW_FRAMES
from retrospeedlab.games.sumspire.waves import wave_bases, wave_rect

FOE_NAMES = {
    SITTER: "Puffcap",
    WALKER: "Scuttle",
    HOPPER: "Boing",
    FLIER: "Flitter",
    WARDEN: "Warden",
    MINION: "Grubling",
    KING: "Hoard King",
}
SPARK_NAMES = {DUST: "Dust", STAR: "Star", CRUMB: "Crumb", RING: "Ring"}
ANIMATION = 16
NUMBER_LIFT = 9
FONT_HEIGHT = 7


def value_color(power: int, value: int, frame: int, near: bool) -> int:
    if power > value:
        return LIME
    if power == value:
        return WHITE
    return WHITE if near and frame // 3 % 2 else RED


def foe_frame(ram: Memory, base: int, frame: int) -> str:
    kind = ram[base + FOE_KIND]
    if kind == HOPPER:
        return "2" if ram[base + FOE_Y] != ram[base + FOE_HOME] else "1"
    return "2" if (frame + base) // ANIMATION % 2 else "1"


def draw_foes(ram: Memory, frame: int) -> None:
    power = power_of(ram)
    for base in living(ram):
        kind = ram[base + FOE_KIND]
        x, y = word(ram, base + FOE_X), PLAYFIELD_TOP + ram[base + FOE_Y]
        flip = kind in (WALKER, MINION) and not ram[base + FOE_DIRECTION]
        sprite(f"{FOE_NAMES[kind]} {foe_frame(ram, base, frame)}", x, y, flip)
        color = value_color(power, foe_value(ram, base), frame, bool(ram[base + FOE_NEAR]))
        centered(x + sprite_size(kind) // 2, y - NUMBER_LIFT, short_number(foe_value(ram, base)), color, 1)


def draw_king(ram: Memory, frame: int) -> None:
    king = load_king(ram)
    if king.state == GONE:
        return
    name = "Hoard King afraid" if king.state == FLEE else "Hoard King gulp" if king.flash else "Hoard King"
    x, y = king.left, PLAYFIELD_TOP + king.top
    sprite(name, x, y, bool(king.facing))
    color = value_color(power_of(ram), king.value, frame, False)
    centered(x + KING_WIDTH // 2, y - 2 * FONT_HEIGHT - 4, short_number(king.value), color, 2)


def draw_waves(ram: Memory, frame: int) -> None:
    for base in wave_bases():
        if not ram[base]:
            continue
        left, top, width, height = wave_rect(ram, base)
        top += PLAYFIELD_TOP
        crest = left + width // 2
        pyxel.tri(left, top + height, crest, top + (frame // 2 % 3), left + width, top + height, ORANGE)
        pyxel.tri(left + 3, top + height, crest, top + 4, left + width - 3, top + height, GOLD)


def draw_swallows(ram: Memory, glub: Glub) -> None:
    for base in range(SWALLOWS, SWALLOWS + SWALLOW_SLOTS * SWALLOW_SIZE, SWALLOW_SIZE):
        timer = ram[base + SWALLOW_TIMER]
        if not timer:
            continue
        kind = ram[base + SWALLOW_KIND]
        progress = timer / SWALLOW_FRAMES
        half = KING_WIDTH // 2 if kind == KING else sprite_size(kind) // 2
        start_x, start_y = word(ram, base + SWALLOW_X) + half, ram[base + SWALLOW_Y] + half
        x = round(glub.center_x + (start_x - glub.center_x) * progress)
        y = round(glub.center_y + (start_y - glub.center_y) * progress) + PLAYFIELD_TOP
        name = "Hoard King" if kind == KING else f"{FOE_NAMES[kind]} 1"
        sprite_scaled(name, x, y, 0.2 + 0.8 * progress)


def draw_sparks(ram: Memory) -> None:
    for base in range(SPARKS, SPARKS + SPARK_SLOTS * SPARK_SIZE, SPARK_SIZE):
        timer = ram[base + SPARK_TIMER]
        if not timer:
            continue
        name = SPARK_NAMES[ram[base + SPARK_KIND]]
        fading = " fading" if timer < SPARK_FRAMES // 2 else ""
        sprite(f"{name}{fading}", word(ram, base + SPARK_X), PLAYFIELD_TOP + ram[base + SPARK_Y], False)


def popup_text(style: int, value: int) -> tuple[str, int]:
    if style == GAIN:
        return f"+{short_number(value)}", LIME
    if style == KING_GAIN:
        return f"+{short_number(value)}", RED
    if style == NEAR_MISS:
        return "CLOSE!", GOLD
    if style == TOO_STRONG:
        return ("TOO BIG!" if value else "OUCH!"), RED
    if style == EVEN:
        return "EVEN!", WHITE
    raise ValueError(f"Unknown popup style {style}")


def draw_popups(ram: Memory) -> None:
    for base in range(POPUPS, POPUPS + POPUP_SLOTS * POPUP_SIZE, POPUP_SIZE):
        if not ram[base + POPUP_TIMER]:
            continue
        text, color = popup_text(ram[base + POPUP_STYLE], triple(ram, base + POPUP_VALUE))
        flash = MINT if ram[base + POPUP_TIMER] % 6 < 2 and ram[base + POPUP_STYLE] == GAIN else color
        centered(word(ram, base + POPUP_X), PLAYFIELD_TOP + ram[base + POPUP_Y], text, flash, 1)


def draw_actors(ram: Memory, glub: Glub) -> None:
    frame = ram[FRAME]
    draw_foes(ram, frame)
    draw_king(ram, frame)
    draw_waves(ram, frame)
    draw_swallows(ram, glub)
