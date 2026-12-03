import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import spot
from retrospeedlab.games.goose_joust.codes import ARENA_BANNER, KEEP, PLAY, QUEEN_BANNER
from retrospeedlab.games.goose_joust.draw import faded, solid, sprite
from retrospeedlab.games.goose_joust.eggs import laid
from retrospeedlab.games.goose_joust.layout import (
    ARENA,
    BANNER,
    BANNER_KIND,
    BOSS_HP,
    CLOCK,
    HERO,
    LIVES,
    MODE,
    SCORE,
    SETTLED,
    SPAWNED,
    TIMER,
    UNSEATED,
)
from retrospeedlab.games.goose_joust.looks import LOOKS
from retrospeedlab.games.goose_joust.palette import GOLD, INK, MIST, RED, STONE, WHITE
from retrospeedlab.games.goose_joust.queen import QUEEN_HP
from retrospeedlab.games.goose_joust.riders import present
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.goose_joust.stage import cleared, current_arena, in_endless
from retrospeedlab.games.goose_joust.tuning import ARENA_TOP, BANNER_FRAMES, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

ROW_ONE, ROW_TWO = 3, 13
LEFT_EDGE, RIGHT_EDGE = 5, 251
LIFE_STEP = 9
PIP_STEP = 7
BANNER_HEIGHT = 30
SLIDE, SLIDE_STEP = 10, 26
LESSON_HIGH, LESSON_LOW = ARENA_TOP + 10, ARENA_TOP + 168
HERO_HIGH = 60
NUDGE_AFTER = 420


def right_text(y: int, label: str, value: str, color: int) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, STONE, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, color, 1)


def remaining(ram: Memory, arena: Arena) -> int:
    return max(0, arena.roster - ram[SPAWNED]) + len(present(ram)) + len(laid(ram))


def heading(ram: Memory, arena: Arena) -> tuple[str, str]:
    if in_endless(ram):
        return f"E{cleared(ram) + 1}", arena.name
    return f"{ram[ARENA] + 1}", arena.name


def draw_tally(ram: Memory, arena: Arena) -> None:
    if arena.piece != KEEP:
        right_text(ROW_TWO, "RIVALS", f"{remaining(ram, arena)}", WHITE)
        return
    left = RIGHT_EDGE - QUEEN_HP * PIP_STEP
    write(FONT, left - text_width("QUEEN", 1) - 4, ROW_TWO, "QUEEN", STONE, 1)
    for pip in range(QUEEN_HP):
        pyxel.rect(left + pip * PIP_STEP, ROW_TWO + 1, PIP_STEP - 2, 5, RED if pip < ram[BOSS_HP] else INK)


def draw_hud(ram: Memory) -> None:
    arena = current_arena(ram)
    look = LOOKS[arena.piece]
    pyxel.rect(0, 0, SCREEN_WIDTH, ARENA_TOP, INK)
    pyxel.line(0, ARENA_TOP - 1, SCREEN_WIDTH, ARENA_TOP - 1, look.accent)
    number, name = heading(ram, arena)
    write(FONT, LEFT_EDGE, ROW_ONE, number, look.accent, 1)
    write(FONT, LEFT_EDGE + text_width(number, 1) + 5, ROW_ONE, name, WHITE, 1)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, TIMER)), WHITE)
    for life in range(ram[LIVES]):
        sprite("Life", LEFT_EDGE + life * LIFE_STEP, ROW_TWO - 1, False)
    score = f"{triple(ram, SCORE):06d}"
    write(FONT, (SCREEN_WIDTH - text_width(score, 1)) // 2, ROW_TWO, score, GOLD, 1)
    draw_tally(ram, arena)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def banner_text(ram: Memory, arena: Arena) -> tuple[str, str]:
    if ram[BANNER_KIND] == QUEEN_BANNER:
        return "SHE WANTS HER MOAT BACK", "THE SWAN QUEEN"
    if ram[BANNER_KIND] == ARENA_BANNER:
        return LOOKS[arena.piece].motto, arena.name
    return "", ""


def draw_banner(ram: Memory) -> None:
    left = ram[BANNER]
    if not left:
        return
    arena = current_arena(ram)
    offset = banner_offset(left)
    top = ARENA_TOP + 70
    small, big = banner_text(ram, arena)
    accent = LOOKS[arena.piece].accent
    faded(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    solid()
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, accent)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, accent)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(small, 1)) // 2, top + 4, small, (MIST, INK), 1)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(big, 2)) // 2, top + 13, big, (accent, INK), 2)


def lesson(ram: Memory) -> str:
    if not ram[UNSEATED]:
        return "COME DOWN ON A RIDER FROM ABOVE" if word(ram, CLOCK) > NUDGE_AFTER else "X: FLAP   ARROWS: STEER"
    return "GRAB THE EGG BEFORE IT HATCHES" if laid(ram) and not ram[SETTLED] else ""


def draw_lesson(ram: Memory) -> None:
    if ram[MODE] != PLAY or in_endless(ram) or ram[ARENA] or ram[BANNER]:
        return
    text = lesson(ram)
    if text:
        draw_card(FONT, LESSON_LOW if spot(ram, HERO)[1] < HERO_HIGH else LESSON_HIGH, text, (WHITE, INK))
