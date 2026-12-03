import pyxel

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.codes import BELL_BANNER, CALL_BANNER, LIT_BANNER, OPEN_BANNER, TILT_BANNER
from retrospeedlab.games.tiltknight.draw import centered
from retrospeedlab.games.tiltknight.palette import GOLD, GREEN, INK, MINT, MIST, RED, SKY, SLATE, WHITE
from retrospeedlab.games.tiltknight.sheet import FONT
from retrospeedlab.games.tiltknight.stage import (
    at_belfry,
    cleared,
    current_playfield,
    floor_index,
    floor_name,
    in_endless,
)
from retrospeedlab.games.tiltknight.tables import TABLES
from retrospeedlab.games.tiltknight.targets import lit_count
from retrospeedlab.games.tiltknight.tuning import (
    BANNER_FRAMES,
    BELL_PHASE,
    FIELD_LEFT,
    FIELD_MIDDLE,
    FIELD_TOP,
    LANE_LEFT,
)

BAND_TOP, BAND_HEIGHT = 120, 46
BANNER_Y = 140
BANNER_RISE = 10
BLINK = 8
LESSON_Y = FIELD_TOP + 16
LESSON_COLORS = (INK, GOLD)
NUDGE_LESSON_UNTIL = 3


def band() -> None:
    pyxel.rect(FIELD_LEFT, BAND_TOP, LANE_LEFT - FIELD_LEFT, BAND_HEIGHT, INK)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(FIELD_LEFT, y, LANE_LEFT - 1, y, SLATE)


def banner_text(ram: Memory) -> tuple[str, int] | None:
    kind = ram[at.BANNER]
    if kind == LIT_BANNER:
        return f"{ram[at.BANNER_VALUE]} OF {current_playfield(ram).targets}", GOLD
    if kind == OPEN_BANNER:
        return ("GUARD DOWN!" if at_belfry(ram) else "LIFT OPEN!"), MINT
    if kind == CALL_BANNER:
        return "LIFT CALLED!", SKY
    if kind == TILT_BANNER:
        return "TILT!", RED
    if kind == BELL_BANNER:
        return ("GUARD UP!" if ram[at.BANNER_VALUE] and ram[at.BANNER_VALUE] % BELL_PHASE == 0 else "DONG!"), WHITE
    return None


def draw_banner(ram: Memory) -> None:
    shown = banner_text(ram) if ram[at.BANNER_TIMER] else None
    if shown is None:
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    centered(FIELD_MIDDLE, BANNER_Y - rise, shown[0], shown[1], 2)


def heading(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS CLIMB"
    if at_belfry(ram):
        return "THE TOP OF THE TOWER"
    return f"FLOOR {floor_index(ram) + 1} OF {len(TABLES)}"


def task(ram: Memory) -> str:
    if at_belfry(ram):
        return "SHIELDS, THEN THE BELL"
    return f"LIGHT {current_playfield(ram).targets} SHIELDS IN ORDER"


def draw_intro(ram: Memory) -> None:
    band()
    centered(FIELD_MIDDLE, BAND_TOP + 6, heading(ram), MIST, 1)
    centered(FIELD_MIDDLE, BAND_TOP + 18, floor_name(ram), GOLD, 2)
    centered(FIELD_MIDDLE, BAND_TOP + 35, task(ram), SKY, 1)


def first_floor(ram: Memory) -> bool:
    return not in_endless(ram) and not ram[at.FLOOR]


def draw_plunge(ram: Memory) -> None:
    if ram[at.MODE_TIMER]:
        draw_intro(ram)
    elif first_floor(ram) and not ram[at.PLUNGER]:
        draw_card(FONT, BANNER_Y, "HOLD DOWN, THEN LET GO", LESSON_COLORS)


def draw_lesson(ram: Memory) -> None:
    if not first_floor(ram):
        return
    lit = lit_count(ram)
    if not lit:
        draw_card(FONT, LESSON_Y, "LEFT ARROW AND X: FLIPPERS", LESSON_COLORS)
    elif lit < NUDGE_LESSON_UNTIL and not word(ram, at.NUDGES):
        draw_card(FONT, LESSON_Y, "Z: NUDGE. TOO HARD TILTS", LESSON_COLORS)


def draw_lift(ram: Memory) -> None:
    band()
    centered(FIELD_MIDDLE, BAND_TOP + 10, "GOING UP!", MINT, 2)
    if in_endless(ram):
        centered(FIELD_MIDDLE, BAND_TOP + 32, f"{cleared(ram) + 1} FLOORS CLIMBED", WHITE, 1)
        return
    split = triple(ram, at.FLOOR_SPLITS + floor_index(ram) * at.SPLIT_SIZE)
    centered(FIELD_MIDDLE, BAND_TOP + 32, stopwatch(split), WHITE, 1)


def draw_drop(ram: Memory) -> None:
    band()
    centered(FIELD_MIDDLE, BAND_TOP + 10, "DRAINED!", RED, 2)
    if in_endless(ram):
        left = max(0, ram[at.BALLS] - 1)
        note = f"{left} BALLS LEFT" if left != 1 else "1 BALL LEFT"
    else:
        note = "BACK TO THE LAUNCHER" if not ram[at.FLOOR] else "DOWN ONE FLOOR"
    centered(FIELD_MIDDLE, BAND_TOP + 32, note, MIST, 1)


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(FIELD_MIDDLE, BAND_TOP + 10, "BELL DOWN!", GOLD, 2)
    centered(FIELD_MIDDLE, BAND_TOP + 32, "THE TOWER IS FREE", GREEN, 1)
