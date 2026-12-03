import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop.codes import PLAY
from retrospeedlab.games.milkhop.draw import label, sprite
from retrospeedlab.games.milkhop.palette import INK, MILK, MUSTARD, RIPPLE, ROSE, STONE, WOOD
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.milkhop.stage import (
    cleared,
    current_district,
    delivered,
    district_index,
    district_name,
    in_endless,
    quota,
)
from retrospeedlab.games.milkhop.traffic import ringing_at
from retrospeedlab.games.milkhop.tuning import FIELD_TOP, MOST_LIVES, ROWS, SCREEN_HEIGHT, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

TEXT_Y = 4
BOTTLES_X, BOTTLE_STEP = 4, 7
HEARTS_X, HEART_STEP = 166, 9
CLOCK_X = 212
HINT_TOP = FIELD_TOP + ROWS * TILE
HINT_Y = HINT_TOP + 5
BLINK = 16
BELL_HINT = "BELL! THE BRIDGE GOES UP"
HOP_LESSON = "ARROWS: HOP ONE TILE"
LONG_HOP_LESSON = "X: WIND UP, LONG HOP OVER TWO"


def dimmed(name: str, x: int, y: int) -> None:
    for color in (MILK, ROSE):
        pyxel.pal(color, STONE)
    sprite(name, x, y)
    pyxel.pal()


def draw_bottles(ram: Memory) -> None:
    if in_endless(ram):
        label(BOTTLES_X, TEXT_Y, f"BOTTLES {cleared(ram)}", MILK, 1)
        return
    for index in range(quota(ram)):
        x = BOTTLES_X + index * BOTTLE_STEP
        (sprite if index < delivered(ram) else dimmed)("Bottle", x, TEXT_Y - 1)


def draw_hearts(ram: Memory) -> None:
    for index in range(MOST_LIVES):
        x = HEARTS_X + index * HEART_STEP
        (sprite if index < ram[at.LIVES] else dimmed)("Heart", x, TEXT_Y)


def bell_ringing(ram: Memory) -> bool:
    return any(ringing_at(lane, word(ram, at.CLOCK)) for lane in current_district(ram).lanes)


def lesson(ram: Memory) -> str | None:
    if in_endless(ram) or district_index(ram) or ram[at.MODE] != PLAY:
        return None
    if not word(ram, at.HOPS):
        return HOP_LESSON
    return None if word(ram, at.LONG_HOPS) else LONG_HOP_LESSON


def draw_strip(ram: Memory) -> None:
    pyxel.rect(0, HINT_TOP, SCREEN_WIDTH, SCREEN_HEIGHT - HINT_TOP, INK)
    pyxel.line(0, HINT_TOP, SCREEN_WIDTH - 1, HINT_TOP, WOOD)
    taught = lesson(ram)
    if taught is not None:
        draw_card(FONT, HINT_Y, taught, (INK, MUSTARD))
        return
    text, color = district_name(ram), RIPPLE
    if bell_ringing(ram) and ram[at.FRAME] // (BLINK // 2) % 2:
        text, color = BELL_HINT, MUSTARD
    label((SCREEN_WIDTH - len(text) * 6) // 2, HINT_Y, text, color, 1)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, FIELD_TOP, INK)
    pyxel.line(0, FIELD_TOP - 1, SCREEN_WIDTH - 1, FIELD_TOP - 1, WOOD)
    draw_bottles(ram)
    draw_hearts(ram)
    label(CLOCK_X, TEXT_Y, stopwatch(triple(ram, at.TIMER)), MILK, 1)
    draw_strip(ram)
