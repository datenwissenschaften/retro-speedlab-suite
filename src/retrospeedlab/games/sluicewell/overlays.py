import pyxel

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell.codes import DOUBLE_BANNER, PLAY, SLUICE_BANNER, SURGE_BANNER
from retrospeedlab.games.sluicewell.draw import centered
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.palette import BRICK, FOAM, INK, MIST, MOSS, SAND, SPRAY, STEEL
from retrospeedlab.games.sluicewell.sheet import FONT
from retrospeedlab.games.sluicewell.stage import cleared, current_lock, in_endless
from retrospeedlab.games.sluicewell.tuning import BANNER_FRAMES, WELL_LEFT, WELL_TOP, WELL_WIDTH

WELL_CENTER = WELL_LEFT + WELL_WIDTH // 2
BAND_TOP, BAND_HEIGHT = WELL_TOP + 64, 64
BANNER_Y = WELL_TOP + 40
BANNERS = {DOUBLE_BANNER: ("DOUBLE!", SAND), SLUICE_BANNER: ("SLUICE!", SPRAY), SURGE_BANNER: ("SURGE!", BRICK)}
BLINK = 8
LESSON_Y = WELL_TOP + 72
LESSON_GAP = 14
STONE_LESSONS = (("X/Z: TURN THE STONE",), ("UP: PLUNGE IT DOWN",))
SLUICE_LESSON_UNTIL = 12
SLUICE_LESSON = ("WATER RISING?", "CLEAR 3 ROWS AT ONCE", "TO OPEN THE SLUICE")


def band() -> None:
    pyxel.rect(WELL_LEFT, BAND_TOP, WELL_WIDTH, BAND_HEIGHT, INK)
    pyxel.line(WELL_LEFT, BAND_TOP, WELL_LEFT + WELL_WIDTH - 1, BAND_TOP, STEEL)
    pyxel.line(WELL_LEFT, BAND_TOP + BAND_HEIGHT - 1, WELL_LEFT + WELL_WIDTH - 1, BAND_TOP + BAND_HEIGHT - 1, STEEL)


def draw_banner(ram: Memory) -> None:
    timer = ram[at.BANNER_TIMER]
    if not timer or ram[at.BANNER] not in BANNERS:
        return
    text, color = BANNERS[ram[at.BANNER]]
    rise = (BANNER_FRAMES - timer) // 4
    centered(WELL_CENTER, BANNER_Y - min(rise, 12), text, color, 2)


def draw_intro(ram: Memory) -> None:
    band()
    lock = current_lock(ram)
    heading = f"ENDLESS LOCK {cleared(ram) + 1}" if in_endless(ram) else f"LOCK {ram[at.LOCK] + 1}"
    centered(WELL_CENTER, BAND_TOP + 8, heading, MIST, 1)
    centered(WELL_CENTER, BAND_TOP + 22, lock.name, SAND, 2)
    centered(WELL_CENTER, BAND_TOP + 46, f"CLEAR {lock.quota} ROWS", FOAM, 1)


def draw_jam(ram: Memory) -> None:
    band()
    centered(WELL_CENTER, BAND_TOP + 14, "JAMMED!", BRICK, 2)
    note = "THE RUN ENDS" if in_endless(ram) else "THE LOCK RESETS"
    centered(WELL_CENTER, BAND_TOP + 40, note, MIST, 1)


def lock_split(ram: Memory) -> int:
    index = min(len(LOCKS) - 1, ram[at.LOCK])
    return triple(ram, at.LOCK_SPLITS + index * at.SPLIT_SIZE)


def draw_clear(ram: Memory) -> None:
    band()
    centered(WELL_CENTER, BAND_TOP + 14, "CLEARED!", MOSS, 2)
    if not in_endless(ram):
        centered(WELL_CENTER, BAND_TOP + 40, stopwatch(lock_split(ram)), FOAM, 1)


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(WELL_CENTER, BAND_TOP + 14, "GATE OPEN!", SPRAY, 2)
    centered(WELL_CENTER, BAND_TOP + 40, "THE BARGE IS THROUGH", FOAM, 1)


def lesson(ram: Memory) -> tuple[str, ...]:
    placed = word(ram, at.STONES_PLACED)
    if placed < len(STONE_LESSONS):
        return STONE_LESSONS[placed]
    fresh = placed < SLUICE_LESSON_UNTIL and not word(ram, at.SLUICES)
    return SLUICE_LESSON if fresh and ram[at.WATER] else ()


def draw_lesson(ram: Memory) -> None:
    if ram[at.MODE] != PLAY or in_endless(ram) or ram[at.LOCK]:
        return
    for index, line in enumerate(lesson(ram)):
        draw_card(FONT, LESSON_Y + index * LESSON_GAP, line, (FOAM, INK))
