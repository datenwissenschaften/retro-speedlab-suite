import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist.districts import BOSS_LOCK
from retrospeedlab.games.caromfist.draw import label, sprite
from retrospeedlab.games.caromfist.palette import BRASS, CORAL, FOAM, FOG, INK, SLATE, WHITE
from retrospeedlab.games.caromfist.sheet import FONT
from retrospeedlab.games.caromfist.stage import (
    at_boss,
    cleared,
    current_boss,
    district,
    district_index,
    in_endless,
    lock_index,
)
from retrospeedlab.games.caromfist.street import foes_left
from retrospeedlab.games.caromfist.tuning import FULL_HEALTH, HUD_HEIGHT, SCREEN_HEIGHT, SCREEN_WIDTH, START_LIVES
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width
from retrospeedlab.games.shared.ram import Memory, triple

TOP_Y, LOW_Y = 3, 12
MARGIN = 6
PIP_STEP, PIP_WIDTH, PIP_HEIGHT = 7, 5, 4
LIVES_X, LIFE_STEP = 66, 9
MOST_SHOWN_LIVES = START_LIVES + 2
FOES_X = 112
BAR_Y, BAR_X, BAR_WIDTH, BAR_HEIGHT = HUD_HEIGHT + 4, 118, 128, 5
LESSON_Y = SCREEN_HEIGHT - 14
LESSONS = ("X: PUNCH  Z: JUMP", "THE THIRD PUNCH LAUNCHES THEM", "HOLD UP OR DOWN TO AIM A LAUNCH")


def stage_label(ram: Memory) -> tuple[str, int]:
    if in_endless(ram):
        return f"ENDLESS  {cleared(ram)} LOCKS", FOAM
    lock = "BOSS" if lock_index(ram) == BOSS_LOCK else str(lock_index(ram) + 1)
    return f"{district_index(ram) + 1}-{lock} {district(ram).name}", BRASS


def draw_health(ram: Memory) -> None:
    for pip in range(FULL_HEALTH):
        color = CORAL if pip < ram[at.HEALTH] else SLATE
        pyxel.rect(MARGIN + pip * PIP_STEP, LOW_Y + 1, PIP_WIDTH, PIP_HEIGHT, color)
    for life in range(min(MOST_SHOWN_LIVES, ram[at.LIVES])):
        sprite("Tamsin icon", LIVES_X + life * LIFE_STEP, LOW_Y - 1, False, 0)


def draw_boss_bar(ram: Memory) -> None:
    boss = current_boss(ram)
    label(MARGIN, BAR_Y - 1, boss.name, WHITE, 1)
    pyxel.rect(BAR_X - 1, BAR_Y - 1, BAR_WIDTH + 2, BAR_HEIGHT + 2, INK)
    pyxel.rect(BAR_X, BAR_Y, BAR_WIDTH * min(ram[at.BOSS_HP], boss.health) // boss.health, BAR_HEIGHT, CORAL)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    pyxel.line(0, HUD_HEIGHT, SCREEN_WIDTH - 1, HUD_HEIGHT, SLATE)
    text, color = stage_label(ram)
    label(MARGIN, TOP_Y, text, color, 1)
    clock = stopwatch(triple(ram, at.TIMER))
    label(SCREEN_WIDTH - MARGIN - text_width(clock, 1), TOP_Y, clock, WHITE, 1)
    draw_health(ram)
    if ram[at.ENGAGED] and not at_boss(ram):
        label(FOES_X, LOW_Y, f"FOES {foes_left(ram)}", FOG, 1)
    best = f"BEST CAROM {ram[at.BEST_CAROM]}"
    label(SCREEN_WIDTH - MARGIN - text_width(best, 1), LOW_Y, best, FOG, 1)
    if at_boss(ram) and ram[at.ENGAGED] and ram[at.BOSS_HP]:
        draw_boss_bar(ram)
    draw_lesson(ram)


def draw_lesson(ram: Memory) -> None:
    if in_endless(ram) or district_index(ram) or lock_index(ram) >= len(LESSONS):
        return
    draw_card(FONT, LESSON_Y, LESSONS[lock_index(ram)], (WHITE, INK))
