import pyxel

from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung.codes import PLAY
from retrospeedlab.games.windrung.draw import centered, label, sprite
from retrospeedlab.games.windrung.field import layer_of
from retrospeedlab.games.windrung.gusts import gust_blowing, gust_warning
from retrospeedlab.games.windrung.palette import GOLD, GRASS, INK, MIST, NIGHT, PALE, SKY, SLATE, STEEL, WHITE
from retrospeedlab.games.windrung.sheet import FONT
from retrospeedlab.games.windrung.stage import cleared, delivery_index, in_endless, sky_index, sky_name
from retrospeedlab.games.windrung.tuning import (
    DELIVERIES_PER_SKY,
    FIELD_TOP,
    JET,
    LAYER_ROWS,
    LAYERS,
    MOST_LIVES,
    SCREEN_WIDTH,
    TILE,
    VIEW_WIDTH,
)

HUD_HEIGHT = 16
TEXT_Y = 5
LETTER_X, LETTER_STEP = 84, 10
CLOCK_X = 162
LIFE_STEP = 8
LIVES_RIGHT = SCREEN_WIDTH - 10
LAYER_HEIGHT = TILE * LAYER_ROWS
STRIP_WIDTH = SCREEN_WIDTH - VIEW_WIDTH
STRIP_CENTER = VIEW_WIDTH + STRIP_WIDTH // 2
CHEVRON_GAP = 4
LEVELS = (1, 7, 13)
BLINK = 6
STRIP_COLORS = (SLATE, NIGHT)
LESSON_Y = 228
LESSONS = ("X: BURNER UP   Z: VENT DOWN", "EACH HEIGHT BLOWS ITS OWN WAY", "ARROWS: A WEAK FAN NUDGE")


def stage_label(ram: Memory) -> tuple[str, int]:
    if in_endless(ram):
        return f"ENDLESS {cleared(ram)}", GRASS
    return sky_name(ram), GOLD


def draw_lesson(ram: Memory) -> None:
    if in_endless(ram) or sky_index(ram) or ram[at.MODE] != PLAY:
        return
    draw_card(FONT, LESSON_Y, LESSONS[delivery_index(ram)], (INK, GOLD))


def draw_letters(ram: Memory) -> None:
    done = delivery_index(ram)
    for index in range(DELIVERIES_PER_SKY):
        sprite("Letter sent" if index < done else "Letter", LETTER_X + index * LETTER_STEP, TEXT_Y)


def draw_lives(ram: Memory) -> None:
    for index in range(MOST_LIVES):
        x = LIVES_RIGHT - index * LIFE_STEP
        if index < ram[at.LIVES]:
            sprite("Life icon", x, TEXT_Y - 1)
        else:
            pyxel.rect(x + 2, TEXT_Y + 2, 2, 2, SLATE)


def draw_top(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    pyxel.line(0, HUD_HEIGHT - 1, SCREEN_WIDTH - 1, HUD_HEIGHT - 1, SKY)
    text, color = stage_label(ram)
    label(4, TEXT_Y, text, color, 1)
    draw_letters(ram)
    centered(CLOCK_X, TEXT_Y, stopwatch(triple(ram, at.TIMER)), PALE, 1)
    draw_lives(ram)


def strength(wind: int) -> int:
    return sum(abs(wind) >= level for level in LEVELS)


def draw_chevrons(center: tuple[int, int], wind: int, color: int) -> None:
    count = strength(wind)
    if not count:
        pyxel.circb(center[0], center[1], 2, color)
        return
    direction = 1 if wind > 0 else -1
    left = center[0] - direction * (count - 1) * CHEVRON_GAP // 2
    for index in range(count):
        tip = left + direction * index * CHEVRON_GAP + direction * 2
        pyxel.line(tip - direction * 3, center[1] - 3, tip, center[1], color)
        pyxel.line(tip, center[1], tip - direction * 3, center[1] + 3, color)


def draw_strip(ram: Memory, winds: list[int], balloon_y: int) -> None:
    pyxel.rect(VIEW_WIDTH, FIELD_TOP, STRIP_WIDTH, LAYERS * LAYER_HEIGHT, INK)
    gusting = ram[at.GUST_LAYER] if gust_blowing(ram) or gust_warning(ram) else LAYERS
    for layer, wind in enumerate(winds):
        top = FIELD_TOP + layer * LAYER_HEIGHT
        pyxel.rect(VIEW_WIDTH + 1, top + 1, STRIP_WIDTH - 1, LAYER_HEIGHT - 2, STRIP_COLORS[layer % 2])
        color = GOLD if abs(wind) >= JET else WHITE
        if layer == gusting and (gust_blowing(ram) or ram[at.FRAME] // BLINK % 2):
            pyxel.rectb(VIEW_WIDTH + 1, top + 1, STRIP_WIDTH - 1, LAYER_HEIGHT - 2, GOLD)
            color = GOLD
        draw_chevrons((STRIP_CENTER, top + LAYER_HEIGHT // 2), wind, color if wind else MIST)
    marker = FIELD_TOP + balloon_y
    here = FIELD_TOP + layer_of(balloon_y) * LAYER_HEIGHT
    pyxel.rectb(VIEW_WIDTH, here, STRIP_WIDTH, LAYER_HEIGHT, STEEL)
    pyxel.tri(VIEW_WIDTH, marker - 3, VIEW_WIDTH, marker + 3, VIEW_WIDTH + 3, marker, WHITE)
