import pyxel

from retrospeedlab.games.saltskid.codes import FINAL_LAP_BANNER, GO_BANNER, LAP_BANNER, SAIL_START_BANNER
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.draw import big_glyph, sprite
from retrospeedlab.games.saltskid.layout import (
    BANNER,
    BANNER_TIMER,
    BEST_LAP,
    CHARGE,
    ENDLESS,
    FRAME,
    LAP,
    LAP_SIZE,
    LAP_TIMES,
    LEVEL,
    MODE_TIMER,
    SAILS_FIRED,
)
from retrospeedlab.games.saltskid.looks import LOOKS
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, INK, NIGHT, ORANGE, RED, ROSE, SALT, SKY, TEAL
from retrospeedlab.games.saltskid.rivals import rival_views
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.tuning import BANNER_FRAMES, COUNT_STEP, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import GLYPH_HEIGHT, GLYPH_WIDTH, write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

COUNT_Y = 76
COUNT_RADIUS = 20
COUNT_SCALE = 4
HINT_Y = 160
LESSON_Y = 30
BANNER_Y = 58
PANEL_TOP, PANEL_HEIGHT = 40, 96
CROWNED_HEIGHT = 112
CONFETTI = (GOLD, ROSE, SKY, SALT, ORANGE, TEAL)
CONFETTI_PIECES = 40


def banner_text(ram: Memory, course: Course) -> tuple[str, int]:
    kind = ram[BANNER]
    if kind == LAP_BANNER:
        return f"LAP {ram[LAP] + 1}", SALT
    if kind == FINAL_LAP_BANNER:
        return "FINAL LAP", GOLD
    if kind == SAIL_START_BANNER:
        return "SAIL START!", GOLD
    if kind == GO_BANNER:
        return "GO!", SKY
    return "", SALT


def draw_banner(ram: Memory, course: Course) -> None:
    text, color = banner_text(ram, course)
    if not ram[BANNER_TIMER] or not text:
        return
    if ram[BANNER_TIMER] < BANNER_FRAMES // 4 and ram[FRAME] % 2:
        return
    write_centered(FONT, BANNER_Y, text, (color, INK), 2)


def draw_countdown(ram: Memory) -> None:
    number = str(ram[MODE_TIMER] // COUNT_STEP + 1)
    centre = SCREEN_WIDTH // 2
    pyxel.circ(centre, COUNT_Y, COUNT_RADIUS, NIGHT)
    pyxel.circb(centre, COUNT_Y, COUNT_RADIUS, GOLD)
    left, top = centre - GLYPH_WIDTH * COUNT_SCALE // 2, COUNT_Y - GLYPH_HEIGHT * COUNT_SCALE // 2
    big_glyph(number, left, top, GOLD if number == "1" else SALT, COUNT_SCALE)
    if first_race(ram):
        draw_card(FONT, HINT_Y, "PRESS X RIGHT ON GO FOR A SAIL START", (SALT, NIGHT))


def first_race(ram: Memory) -> bool:
    return not ram[ENDLESS] and not ram[LEVEL]


def draw_lesson(ram: Memory) -> None:
    if not first_race(ram) or ram[LAP] or word(ram, SAILS_FIRED):
        return
    text = "LET GO OF Z TO FIRE THE SAIL" if word(ram, CHARGE) else "HOLD Z THROUGH A BEND TO DRIFT"
    draw_card(FONT, LESSON_Y, text, (SALT, NIGHT))


def panel(height: int) -> None:
    pyxel.rect(0, PANEL_TOP, SCREEN_WIDTH, height, NIGHT)
    pyxel.line(0, PANEL_TOP, SCREEN_WIDTH, PANEL_TOP, DUSK)
    pyxel.line(0, PANEL_TOP + height, SCREEN_WIDTH, PANEL_TOP + height, DUSK)


def lap_lines(ram: Memory, course: Course, top: int) -> None:
    for lap in range(course.laps):
        time = triple(ram, LAP_TIMES + lap * LAP_SIZE)
        write_centered(FONT, top + lap * 10, f"LAP {lap + 1}  {stopwatch(time)}", (HAZE, INK), 1)
    write_centered(FONT, top + course.laps * 10 + 2, f"BEST {stopwatch(triple(ram, BEST_LAP))}", (GOLD, INK), 1)


def draw_finish(ram: Memory, course: Course) -> None:
    panel(PANEL_HEIGHT)
    write_centered(FONT, PANEL_TOP + 8, "1ST PLACE!", (GOLD, INK), 2)
    write_centered(FONT, PANEL_TOP + 28, course.name, (SALT, INK), 1)
    lap_lines(ram, course, PANEL_TOP + 42)


def winner_name(ram: Memory, course: Course) -> str:
    done = [view for view in rival_views(ram) if view.done]
    return LOOKS[course.rivals[done[0].slot].look].name if done else "A RIVAL"


def draw_lost(ram: Memory, course: Course) -> None:
    panel(PANEL_HEIGHT)
    write_centered(FONT, PANEL_TOP + 10, "OUTSAILED!", (RED, INK), 2)
    write_centered(FONT, PANEL_TOP + 32, f"{winner_name(ram, course)} TOOK THE FLAG", (SALT, INK), 1)
    advice = "THE RUN ENDS HERE" if ram[ENDLESS] else "ONLY 1ST PLACE GOES ON"
    write_centered(FONT, PANEL_TOP + 46, advice, (HAZE, INK), 1)
    write_centered(FONT, PANEL_TOP + 58, "SLIDE LONGER. FIRE LATER.", (GOLD, INK), 1)


def draw_confetti(frame: int) -> None:
    for piece in range(CONFETTI_PIECES):
        x = (piece * 53 + frame * (1 + piece % 3)) % SCREEN_WIDTH
        y = (piece * 29 + frame * (2 + piece % 2)) % 200 + 20
        pyxel.rect(x, y, 2, 2, CONFETTI[piece % len(CONFETTI)])


def draw_crowned(ram: Memory, course: Course) -> None:
    draw_confetti(ram[FRAME])
    panel(CROWNED_HEIGHT)
    write_centered(FONT, PANEL_TOP + 8, "CHAMPION!", (GOLD, INK), 2)
    write_centered(FONT, PANEL_TOP + 28, "THE GRAND FLAT IS YOURS", (SALT, INK), 1)
    sprite("Trophy", SCREEN_WIDTH // 2 - 8, PANEL_TOP + 42)
    lap_lines(ram, course, PANEL_TOP + 62)
