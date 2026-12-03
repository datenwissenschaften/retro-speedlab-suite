import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.assault import call_bonus, spawning, stage_of, waiting
from retrospeedlab.games.drumfort.cast import DEFENDERS, FOES
from retrospeedlab.games.drumfort.codes import (
    BOSS_BANNER,
    BREACH_BANNER,
    FERROX,
    FINAL_BANNER,
    PLAY,
    RAGE_BANNER,
    WAVE_BANNER,
)
from retrospeedlab.games.drumfort.drum import slot
from retrospeedlab.games.drumfort.drumview import NAMES
from retrospeedlab.games.drumfort.endless import cleared, endless
from retrospeedlab.games.drumfort.grid import COLUMNS, LANES
from retrospeedlab.games.drumfort.palette import (
    BRASS,
    BRONZE,
    CREAM,
    GOLD,
    INK,
    IRON,
    MAROON,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
    SKY,
    STEEL,
)
from retrospeedlab.games.drumfort.roster import foe_hp, live_foes
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.sprites import animation, blit, blit_foot, blit_foot_shade
from retrospeedlab.games.drumfort.stages import FINAL_LEVEL
from retrospeedlab.games.drumfort.tuning import START_LOCKS
from retrospeedlab.games.shared import card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write_centered, write_shadowed
from retrospeedlab.games.shared.ram import triple, word

TOP_BAR, BOTTOM_TOP = 31, 224
CARD_LEFT, CARD_STEP, CARD_WIDTH, CARD_HEIGHT, CARD_TOP = 72, 27, 25, 28, 2
CARD_FOOT = 20
LOCK_LEFT, LOCK_STEP, LOCK_Y = 217, 12, 9
SHADOW = (CREAM, NIGHT)
METER_LEFT, METER_WIDTH, METER_Y = 76, 84, 230
BANNER_TOP, BANNER_HEIGHT = 112, 34
BOSS_BAR_LEFT, BOSS_BAR_WIDTH = 62, 186
PLATE_TOP, PLATE_HEIGHT, PLATE_PADDING = 32, 11, 4
LESSON_Y = 212
SWITCH_LESSON_PLANTS = 3


def draw_cogs(ram: bytes) -> None:
    blit("Cog", 11, 12)
    write_shadowed(FONT, 22, 6, f"{word(ram, at.COGS)}", (GOLD, MAROON), 2)
    if ram[at.SPIN_TIMER] and ram[at.FRAME] % 8 < 6:
        write_shadowed(FONT, 6, 23, "SPIN x2", (ORANGE, NIGHT), 1)
        return
    write_shadowed(FONT, 6, 23, "COGS", (BRASS, NIGHT), 1)


def draw_card(ram: bytes, index: int, kind: int, frame: int) -> None:
    x = CARD_LEFT + index * CARD_STEP
    spec = DEFENDERS[kind]
    affordable = word(ram, at.COGS) >= spec.cost
    chosen = ram[at.CARD] == index
    pyxel.rect(x, CARD_TOP, CARD_WIDTH, CARD_HEIGHT, PLUM if chosen else NIGHT)
    border = (GOLD if frame % 16 < 8 else CREAM) if chosen else BRONZE
    pyxel.rectb(x, CARD_TOP, CARD_WIDTH, CARD_HEIGHT, border)
    if affordable:
        blit_foot(f"{NAMES[kind]} 1", x + CARD_WIDTH // 2, CARD_TOP + CARD_FOOT)
    else:
        blit_foot_shade(f"{NAMES[kind]} 1", x + CARD_WIDTH // 2, CARD_TOP + CARD_FOOT, IRON)
    cost = f"{spec.cost}"
    colour = GOLD if affordable else RUST
    write_shadowed(FONT, x + (CARD_WIDTH - text_width(cost, 1)) // 2 + 1, CARD_TOP + CARD_FOOT, cost, (colour, INK), 1)


def draw_locks(ram: bytes) -> None:
    for index in range(START_LOCKS):
        blit("Lock" if index < ram[at.LOCKS] else "Broken lock", LOCK_LEFT + index * LOCK_STEP, LOCK_Y)
    clock = stopwatch(triple(ram, at.SPLIT))
    write_shadowed(FONT, 253 - text_width(clock, 1), 21, clock, (SKY, NIGHT), 1)


def draw_top_bar(ram: bytes, frame: int) -> None:
    pyxel.rect(0, 0, 256, TOP_BAR, NIGHT)
    pyxel.line(0, TOP_BAR, 255, TOP_BAR, BRASS)
    draw_cogs(ram)
    for index, kind in enumerate(stage_of(ram).cards):
        draw_card(ram, index, kind, frame)
    draw_locks(ram)


def draw_wave_meter(ram: bytes, frame: int) -> None:
    stage = stage_of(ram)
    write_shadowed(FONT, 18, METER_Y, f"WAVE {ram[at.WAVE]}/{len(stage.waves)}", SHADOW, 1)
    if spawning(ram):
        write_shadowed(FONT, METER_LEFT, METER_Y, "INCOMING!", (RUST if frame % 12 < 6 else ORANGE, NIGHT), 1)
        return
    if not waiting(ram):
        left = sum(1 for _ in live_foes(ram))
        write_shadowed(FONT, METER_LEFT, METER_Y, f"{left} RUST LEFT", (STEEL, NIGHT), 1)
        return
    rest = stage.first_rest if ram[at.WAVE] == 0 else stage.rest
    filled = METER_WIDTH * word(ram, at.COUNTDOWN) // rest
    pyxel.rect(METER_LEFT - 1, METER_Y, METER_WIDTH + 2, 7, INK)
    pyxel.rect(METER_LEFT, METER_Y + 1, filled, 5, SKY)
    prompt = f"START +{call_bonus(ram)}"
    write_shadowed(FONT, 250 - text_width(prompt, 1), METER_Y, prompt, (GOLD if frame % 20 < 12 else CREAM, NIGHT), 1)


def draw_boss_meter(ram: bytes, boss: int) -> None:
    write_shadowed(FONT, 18, METER_Y, "FERROX", (RUST, NIGHT), 1)
    pyxel.rect(BOSS_BAR_LEFT - 1, METER_Y, BOSS_BAR_WIDTH + 2, 7, INK)
    filled = BOSS_BAR_WIDTH * foe_hp(ram, boss) // FOES[FERROX].hp
    pyxel.rect(BOSS_BAR_LEFT, METER_Y + 1, filled, 5, RUST)
    pyxel.line(BOSS_BAR_LEFT, METER_Y + 1, BOSS_BAR_LEFT + filled - 1, METER_Y + 1, ORANGE)


def draw_bottom_bar(ram: bytes, frame: int) -> None:
    pyxel.rect(0, BOTTOM_TOP, 256, 240 - BOTTOM_TOP, NIGHT)
    pyxel.line(0, BOTTOM_TOP, 255, BOTTOM_TOP, BRASS)
    blit_foot(f"Pim {2 if ram[at.TURN_TIMER] else 1}", 8, 240)
    bosses = [base for base in live_foes(ram) if ram[base + at.FOE_KIND] == FERROX]
    if bosses:
        draw_boss_meter(ram, bosses[0])
        return
    draw_wave_meter(ram, frame)


def banner_lines(ram: bytes) -> tuple[str, str, tuple[int, int]]:
    kind, value = ram[at.BANNER_KIND], ram[at.BANNER_VALUE]
    if kind == WAVE_BANNER:
        return f"WAVE {value}", "THE RUST ADVANCES", (GOLD, MAROON)
    if kind == FINAL_BANNER:
        return "FINAL WAVE", "FERROX AWAKENS" if ram[at.LEVEL] == FINAL_LEVEL else "HOLD THE DRUM", (ORANGE, MAROON)
    if kind == BREACH_BANNER:
        return "BREACH!", f"{value} LOCKS LEFT", (RUST, NIGHT)
    if kind == BOSS_BANNER:
        return "FERROX", "THE RUST HEART BEATS", (RUST, NIGHT)
    if kind == RAGE_BANNER:
        return "FERROX RAGES", "MORE RUST POURS OUT", (RUST, NIGHT)
    return "", "", SHADOW


def draw_banner(ram: bytes, frame: int) -> None:
    if not ram[at.BANNER]:
        return
    title, detail, colours = banner_lines(ram)
    pyxel.rect(0, BANNER_TOP, 256, BANNER_HEIGHT, INK)
    pyxel.line(0, BANNER_TOP, 255, BANNER_TOP, colours[0])
    pyxel.line(0, BANNER_TOP + BANNER_HEIGHT - 1, 255, BANNER_TOP + BANNER_HEIGHT - 1, colours[0])
    write_centered(FONT, BANNER_TOP + 4, title, colours, 2)
    if frame % 30 < 24:
        write_centered(FONT, BANNER_TOP + 23, detail, SHADOW, 1)
    blit(f"Gear {animation(frame, 2)}", 14, BANNER_TOP + BANNER_HEIGHT // 2)
    blit(f"Gear {3 - animation(frame, 2)}", 242, BANNER_TOP + BANNER_HEIGHT // 2)


def draw_endless_plate(ram: bytes) -> None:
    label = f"ENDLESS {cleared(ram)}  SCORE {triple(ram, at.SCORE):07d}"
    width = text_width(label, 1) + PLATE_PADDING * 2
    left = (256 - width) // 2
    pyxel.rect(left, PLATE_TOP, width, PLATE_HEIGHT, NIGHT)
    pyxel.rectb(left, PLATE_TOP, width, PLATE_HEIGHT, BRASS)
    write_shadowed(FONT, left + PLATE_PADDING, PLATE_TOP + 2, label, (ORANGE, INK), 1)


def draw_hud(ram: bytes, frame: int) -> None:
    draw_top_bar(ram, frame)
    if endless(ram):
        draw_endless_plate(ram)
    draw_bottom_bar(ram, frame)
    draw_banner(ram, frame)
    draw_lesson(ram)


def planted(ram: bytes) -> int:
    return sum(1 for row in range(LANES) for column in range(COLUMNS) if ram[slot(row, column) + at.DEFENDER_KIND])


def lesson(ram: bytes) -> str:
    plants = planted(ram)
    if not plants:
        return "ARROWS AIM. X PLANTS THE CARD YOU HOLD"
    if plants < SWITCH_LESSON_PLANTS and not ram[at.CARD]:
        return "SHIFT: PICK THE NEXT CARD"
    if not ram[at.WAVE]:
        return ""
    if not word(ram, at.TURNS):
        return "HOLD Z, TAP UP OR DOWN: TURN THE DRUM"
    if not ram[at.CALLS] and waiting(ram):
        return "ENTER: CALL THE NEXT WAVE FOR COGS"
    return ""


def draw_lesson(ram: bytes) -> None:
    if endless(ram) or ram[at.LEVEL] or ram[at.BANNER] or ram[at.MODE] != PLAY:
        return
    text = lesson(ram)
    if text:
        card.draw_card(FONT, LESSON_Y, text, (CREAM, NIGHT))
