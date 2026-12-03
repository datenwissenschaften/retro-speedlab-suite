import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop.borer import borer_active
from retrospeedlab.games.fusehop.draw import centered, label, sprite
from retrospeedlab.games.fusehop.grid import pins_left
from retrospeedlab.games.fusehop.palette import CREAM, ICE, INK, MINT, OCHRE, RUST, SHADOW, SKY
from retrospeedlab.games.fusehop.sheet import FONT
from retrospeedlab.games.fusehop.stage import at_borer, chamber_index, cleared, in_endless, mine_index, mine_name
from retrospeedlab.games.fusehop.tuning import (
    BORER_LIFE,
    FIELD_HEIGHT,
    FIELD_TOP,
    FIRST_FUSE,
    FUSE_STEP,
    MOST_LIVES,
    QUICKEST_FUSE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

HUD_HEIGHT = 16
TEXT_Y = 5
ICON_Y = 5
JAR_X, FUSE_X, PIN_X, CLOCK_X = 108, 130, 150, 188
ICON_STEP = 8
PIP_STEP = 4
LIVES_RIGHT = SCREEN_WIDTH - 12
LARGEST_DIGIT = 9
FUSE_LEVELS = (FIRST_FUSE - QUICKEST_FUSE) // FUSE_STEP
BAR_TOP = FIELD_TOP + FIELD_HEIGHT + 2
BAR_LEFT, BAR_WIDTH = 72, 112
LESSON_Y = SCREEN_HEIGHT - 10
LESSONS = ("X: DROP A JAR, STAND BY IT, FLY", "Z: KICK A JAR THE WAY YOU FACE")


def stage_label(ram: Memory) -> tuple[str, int]:
    if in_endless(ram):
        return f"ENDLESS {cleared(ram)}", MINT
    if at_borer(ram):
        return mine_name(ram), RUST
    return f"{mine_name(ram)} {chamber_index(ram) + 1}", OCHRE


def draw_lives(ram: Memory) -> None:
    for index in range(MOST_LIVES):
        x = LIVES_RIGHT - index * ICON_STEP
        if index < ram[at.LIVES]:
            sprite("Life icon", x, ICON_Y - 1)
        else:
            pyxel.rect(x + 2, ICON_Y + 2, 3, 2, SHADOW)


def draw_fuse(ram: Memory) -> None:
    sprite("Fuse icon", FUSE_X, ICON_Y)
    quick = (FIRST_FUSE - ram[at.FUSE]) // FUSE_STEP
    for level in range(FUSE_LEVELS):
        color = OCHRE if level < quick else SHADOW
        pyxel.rect(FUSE_X + 9 + level * PIP_STEP, ICON_Y + 1, 3, 5, color)


def draw_borer_bar(ram: Memory) -> None:
    if not at_borer(ram) or not borer_active(ram):
        return
    pyxel.rect(BAR_LEFT, BAR_TOP, BAR_WIDTH, 5, INK)
    pyxel.rect(BAR_LEFT, BAR_TOP, BAR_WIDTH * ram[at.BORER_HP] // BORER_LIFE, 5, RUST)
    pyxel.rectb(BAR_LEFT - 1, BAR_TOP - 1, BAR_WIDTH + 2, 7, CREAM)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    pyxel.line(0, HUD_HEIGHT, SCREEN_WIDTH - 1, HUD_HEIGHT, SKY)
    text, color = stage_label(ram)
    label(4, TEXT_Y, text, color, 1)
    sprite("Jar icon", JAR_X, ICON_Y)
    label(JAR_X + 9, TEXT_Y, f"x{min(ram[at.CAPACITY], LARGEST_DIGIT)}", CREAM, 1)
    draw_fuse(ram)
    sprite("Pin icon", PIN_X, ICON_Y)
    pins = pins_left(ram)
    label(PIN_X + 9, TEXT_Y, str(min(pins, LARGEST_DIGIT)), RUST if pins else MINT, 1)
    centered(CLOCK_X, TEXT_Y, stopwatch(triple(ram, at.TIMER)), ICE, 1)
    draw_lives(ram)
    draw_borer_bar(ram)
    draw_lesson(ram)


def draw_lesson(ram: Memory) -> None:
    if in_endless(ram) or mine_index(ram) or chamber_index(ram) >= len(LESSONS):
        return
    if chamber_index(ram) == 0 and word(ram, at.HOPS):
        return
    draw_card(FONT, LESSON_Y, LESSONS[chamber_index(ram)], (CREAM, INK))
