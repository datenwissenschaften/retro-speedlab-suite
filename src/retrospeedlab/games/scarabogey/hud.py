import pyxel

from retrospeedlab.games.scarabogey.codes import AIM, CROWNED, METER, ROLL, SUNK, WIN
from retrospeedlab.games.scarabogey.course import GARDENS
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import (
    BANNER_TIMER,
    ENDLESS,
    ENDLESS_CLEARED,
    GARDEN,
    HOLE,
    HOPPED,
    MODE,
    STROKES,
    TIMER,
    TOTAL_PAR,
    TOTAL_STROKES,
)
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, LIME, NIGHT, RED, SKY
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.tuning import BUST_OVER_PAR, HUD_HEIGHT, SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.ram import Memory, triple, word

LESSONS = {AIM: "LEFT RIGHT: AIM  X: SWING", METER: "X: SHOOT  Z: CANCEL", ROLL: "Z: HOP THE BALL, ONCE PER SHOT"}
LESSON_Y = SCREEN_HEIGHT - 12
MARGIN, TEXT_Y, GAP = 3, 4, 7


FINISHED = frozenset({SUNK, CROWNED, WIN})


def round_score(ram: Memory) -> int:
    playing = 0 if ram[MODE] in FINISHED else ram[STROKES]
    return word(ram, TOTAL_STROKES) - playing - word(ram, TOTAL_PAR)


def score_text(score: int) -> str:
    return "E" if score == 0 else f"{score:+d}"


def hole_place(ram: Memory) -> str:
    if ram[ENDLESS]:
        return f"ENDLESS HOLE {word(ram, ENDLESS_CLEARED) + 1}"
    if ram[GARDEN] >= len(GARDENS) - 1:
        return "THE FINALE"
    return f"{GARDENS[ram[GARDEN]].name}  HOLE {ram[HOLE] + 1}"


def hole_title(ram: Memory, hole: Hole) -> str:
    if ram[ENDLESS]:
        return f"#{word(ram, ENDLESS_CLEARED) + 1} {hole.name}"
    if ram[GARDEN] >= len(GARDENS) - 1:
        return hole.name
    return f"{ram[GARDEN] + 1}-{ram[HOLE] + 1} {hole.name}"


def readouts(ram: Memory, hole: Hole) -> list[tuple[str, int]]:
    limit = hole.par + BUST_OVER_PAR
    strokes = ram[STROKES]
    shown = [(f"PAR {hole.par}", SKY), (f"{strokes}/{limit}", RED if strokes + 1 >= limit else LIME)]
    if not ram[ENDLESS]:
        shown.append((score_text(round_score(ram)), GOLD))
    return [*shown, (stopwatch(triple(ram, TIMER)), CREAM)]


def draw_bar(ram: Memory, hole: Hole) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, NIGHT)
    pyxel.line(0, HUD_HEIGHT - 1, SCREEN_WIDTH, HUD_HEIGHT - 1, INK)
    write(FONT, MARGIN, TEXT_Y, hole_title(ram, hole), CREAM, 1)
    right = SCREEN_WIDTH - MARGIN
    for text, color in reversed(readouts(ram, hole)):
        right -= text_width(text, 1)
        write(FONT, right, TEXT_Y, text, color, 1)
        right -= GAP


def draw_lesson(ram: Memory) -> None:
    mode = ram[MODE]
    if ram[BANNER_TIMER] or ram[ENDLESS] or ram[GARDEN] or ram[HOLE] or mode not in LESSONS:
        return
    if mode == ROLL and ram[HOPPED]:
        return
    draw_card(FONT, LESSON_Y, LESSONS[mode], (CREAM, INK))


def draw_hud(ram: Memory, hole: Hole) -> None:
    draw_bar(ram, hole)
    draw_lesson(ram)
