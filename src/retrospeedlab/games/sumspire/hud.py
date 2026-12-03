import pyxel

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.sumspire.codes import AFRAID, BIGGER, HUGE, LARGE, OPEN, ROARS
from retrospeedlab.games.sumspire.draw import centered, short_number, sprite
from retrospeedlab.games.sumspire.floors import Tower
from retrospeedlab.games.sumspire.layout import (
    BANNER,
    BANNER_TIMER,
    CHAIN,
    CHAIN_TIMER,
    ENDLESS,
    ENDLESS_CLEARED,
    FLOOR,
    FRAME,
    HEALTH,
    LEVEL,
    LIVES,
    SHOWN_POWER,
    TIMER,
    TOTAL_EATEN,
)
from retrospeedlab.games.sumspire.palette import DUSK, GOLD, INK, LIME, MINT, MIST, NIGHT, ORANGE, RED, STONE, WHITE
from retrospeedlab.games.sumspire.sheet import FONT
from retrospeedlab.games.sumspire.tuning import MAX_HEALTH, PLAYFIELD_TOP, POWER_LIMIT, SCREEN_WIDTH

ROW_ONE, ROW_TWO = 4, 15
LEFT_EDGE, RIGHT_EDGE = 6, 250
HEART_STEP = 9
LESSON_Y = 228
FLOOR_LESSONS = ("X: JUMP. HOLD IT TO GO HIGHER", "Z: LUNGE THE WAY YOU FACE", "BIG IS HEAVY. EAT ONLY WHAT YOU NEED")
BANNER_Y = PLAYFIELD_TOP + 22
BANNERS = {
    BIGGER: ("BIGGER!", MINT),
    HUGE: ("HUGE AND HEAVY!", ORANGE),
    OPEN: ("THE DOOR OPENS!", GOLD),
    AFRAID: ("THE KING FEARS YOU!", LIME),
    ROARS: ("THE KING ROARS!", RED),
}


def right_text(y: int, text: str, color: int) -> None:
    write(FONT, RIGHT_EDGE - text_width(text, 1), y, text, color, 1)


def vitals(ram: Memory) -> None:
    for index in range(MAX_HEALTH):
        sprite("Heart" if index < ram[HEALTH] else "Empty heart", LEFT_EDGE + index * HEART_STEP, ROW_TWO + 1, False)
    write(FONT, LEFT_EDGE + MAX_HEALTH * HEART_STEP + 2, ROW_TWO + 1, f"x{ram[LIVES]}", WHITE, 1)


def growth(tower: Tower, size: int, power: int) -> tuple[str, int]:
    if size == LARGE:
        return "HEAVY", ORANGE
    threshold = tower.growth[size]
    if threshold > POWER_LIMIT:
        return "TOP SIZE", MINT
    return f"GROW {short_number(threshold)}", MINT if power < threshold else GOLD


def chained(ram: Memory) -> tuple[str, int]:
    return f"CHAIN x{ram[CHAIN]}", GOLD if ram[FRAME] // 4 % 2 else ORANGE


def progress(ram: Memory) -> str:
    if ram[ENDLESS]:
        return f"CLEARED {word(ram, ENDLESS_CLEARED)}"
    return f"{ram[LEVEL] + 1}-{ram[FLOOR] + 1}"


def draw_hud(ram: Memory, tower: Tower, size: int) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, DUSK)
    write(FONT, LEFT_EDGE, ROW_ONE, tower.name, GOLD if ram[ENDLESS] else STONE, 1)
    write(FONT, LEFT_EDGE + text_width(tower.name, 1) + 6, ROW_ONE, progress(ram), MIST, 1)
    right_text(ROW_ONE, stopwatch(triple(ram, TIMER)), WHITE)
    vitals(ram)
    power = triple(ram, SHOWN_POWER)
    centered(SCREEN_WIDTH // 2, ROW_TWO - 3, "MAX" if power >= POWER_LIMIT else str(power), GOLD, 2)
    label, color = chained(ram) if ram[CHAIN_TIMER] and ram[CHAIN] > 1 else growth(tower, size, power)
    right_text(ROW_TWO + 1, label, color)
    pyxel.line(0, PLAYFIELD_TOP - 2, SCREEN_WIDTH, PLAYFIELD_TOP - 2, NIGHT)
    draw_lesson(ram)


def lesson(ram: Memory) -> str:
    floor = ram[FLOOR]
    if not floor and not word(ram, TOTAL_EATEN):
        return "TOUCH A SMALLER NUMBER TO SWALLOW IT"
    return FLOOR_LESSONS[floor] if floor < len(FLOOR_LESSONS) else ""


def draw_lesson(ram: Memory) -> None:
    if ram[ENDLESS] or ram[LEVEL]:
        return
    text = lesson(ram)
    if text:
        draw_card(FONT, LESSON_Y, text, (WHITE, INK))


def draw_banner(ram: Memory) -> None:
    timer = ram[BANNER_TIMER]
    if not timer or ram[BANNER] not in BANNERS:
        return
    text, color = BANNERS[ram[BANNER]]
    shown = WHITE if ram[FRAME] // 4 % 2 else color
    centered(SCREEN_WIDTH // 2, BANNER_Y, text, shown, 2)
