import pyxel

from retrospeedlab.games.quilt_night.codes import PLAY
from retrospeedlab.games.quilt_night.draw import label, right_aligned, sprite
from retrospeedlab.games.quilt_night.layout import FRAME, LEVEL, LIVES, MODE, SEWN, STILL, STITCHES, STITCHING, TIMER
from retrospeedlab.games.quilt_night.palette import CREAM, DUSK, GOLD, INK, MOON, NIGHT, ROSE, RUST, SAGE, SLATE
from retrospeedlab.games.quilt_night.quilt import Quilt
from retrospeedlab.games.quilt_night.sheet import FONT
from retrospeedlab.games.quilt_night.stage import goal_cells, in_endless, quilt_label
from retrospeedlab.games.quilt_night.stitch import steps_used
from retrospeedlab.games.quilt_night.tuning import (
    CELLS,
    FRAY_DELAY,
    HINT_TOP,
    HUD_HEIGHT,
    MOST_LIVES,
    PERCENT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

PERCENT_X = 108
BAR_X, BAR_Y, BAR_WIDTH, BAR_HEIGHT = 150, 12, 50, 4
THIMBLE_STEP = 9
SPOOL_X, METER_X, METER_WIDTH = 4, 16, 64
HINT_X = 88
BLINK = 8
STITCH_LESSON = "HOLD X AND AN ARROW TO STITCH"
CLOSE_LESSON = "CLOSE IT ON A GOLD SEAM"
REEL_LESSON = "HOLD Z TO REEL THE THREAD BACK"


def percent(cells: int) -> int:
    return cells * PERCENT // CELLS


def draw_progress(ram: Memory, quilt: Quilt) -> None:
    sewn, goal = word(ram, SEWN), goal_cells(quilt)
    reached = sewn >= goal
    label(PERCENT_X, 4, f"{percent(sewn)}%", GOLD if reached else CREAM, 2)
    label(BAR_X, 2, f"SEW {quilt.goal}%", MOON, 1)
    pyxel.rect(BAR_X, BAR_Y, BAR_WIDTH, BAR_HEIGHT, NIGHT)
    pyxel.rect(BAR_X, BAR_Y, min(BAR_WIDTH, sewn * BAR_WIDTH // goal), BAR_HEIGHT, SAGE if reached else ROSE)
    pyxel.rectb(BAR_X - 1, BAR_Y - 1, BAR_WIDTH + 2, BAR_HEIGHT + 2, SLATE)


def draw_lives(ram: Memory) -> None:
    for index in range(MOST_LIVES):
        x = SCREEN_WIDTH - 4 - (MOST_LIVES - index) * THIMBLE_STEP
        if index < ram[LIVES]:
            sprite("Thimble", x, 11)
        else:
            pyxel.rectb(x + 1, 12, 5, 5, DUSK)


def draw_spool(ram: Memory, quilt: Quilt) -> None:
    sprite("Spool", SPOOL_X, HINT_TOP + 5)
    left = quilt.spool - steps_used(ram)
    pyxel.rect(METER_X, HINT_TOP + 8, METER_WIDTH, 4, NIGHT)
    color = RUST if left * 4 <= quilt.spool else GOLD
    pyxel.rect(METER_X, HINT_TOP + 8, left * METER_WIDTH // quilt.spool, 4, color)
    pyxel.rectb(METER_X - 1, HINT_TOP + 7, METER_WIDTH + 2, 6, SLATE)


def lesson(ram: Memory) -> str | None:
    if in_endless(ram) or ram[LEVEL] or ram[MODE] != PLAY or word(ram, STITCHES) > 1:
        return None
    if word(ram, STITCHES):
        return REEL_LESSON if ram[STITCHING] else None
    return CLOSE_LESSON if ram[STITCHING] else STITCH_LESSON


def warning(ram: Memory, quilt: Quilt) -> str | None:
    if ram[STITCHING] and ram[STILL] > FRAY_DELAY // 2:
        return "KEEP MOVING OR IT FRAYS"
    if ram[STITCHING] and steps_used(ram) >= quilt.spool:
        return "OUT OF THREAD: HOLD Z"
    return None


def draw_hint(ram: Memory, quilt: Quilt) -> None:
    pyxel.rect(0, HINT_TOP, SCREEN_WIDTH, SCREEN_HEIGHT - HINT_TOP, INK)
    taught = lesson(ram)
    if taught is not None:
        draw_card(FONT, HINT_TOP + 6, taught, (INK, GOLD))
        return
    draw_spool(ram, quilt)
    alarm = warning(ram, quilt)
    if alarm is None:
        label(HINT_X, HINT_TOP + 6, quilt.tagline, MOON, 1)
        return
    label(HINT_X, HINT_TOP + 6, alarm, CREAM if ram[FRAME] // BLINK % 2 else ROSE, 1)


def draw_hud(ram: Memory, quilt: Quilt) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    label(4, 2, quilt_label(ram), MOON if in_endless(ram) else GOLD, 1)
    label(4, 11, quilt.name, CREAM, 1)
    draw_progress(ram, quilt)
    right_aligned(SCREEN_WIDTH - 4, 2, stopwatch(triple(ram, TIMER)), CREAM, 1)
    draw_lives(ram)
    draw_hint(ram, quilt)
