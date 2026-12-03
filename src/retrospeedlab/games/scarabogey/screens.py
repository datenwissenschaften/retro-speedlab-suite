import pyxel

from retrospeedlab.games.scarabogey.course import GARDENS, Garden
from retrospeedlab.games.scarabogey.draw import scaled_sprite
from retrospeedlab.games.scarabogey.hud import round_score, score_text
from retrospeedlab.games.scarabogey.layout import (
    ACES,
    BUSTS,
    ENDLESS,
    FRAME,
    GARDEN,
    HOPS,
    MODE_TIMER,
    SPLASHES,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    TOTAL_PAR,
    TOTAL_STROKES,
)
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, LIME, NIGHT, SKY, STONE
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.stage import hole_of
from retrospeedlab.games.scarabogey.themes import THEMES
from retrospeedlab.games.scarabogey.thumbs import THUMB_SCALE, draw_thumb
from retrospeedlab.games.scarabogey.tuning import COLUMNS, SCREEN_WIDTH, VIEW_ROWS
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

THUMB_WIDTH = COLUMNS * THUMB_SCALE
THUMB_HEIGHT = VIEW_ROWS * THUMB_SCALE
THUMB_TOP = 104
THUMB_GAP = 12
CARD_TOP = 88
CARD_COLUMNS = 3
CARD_ROWS = 20
CARD_ROW_GAP = 18
SPLIT_TOP = 70
SPLIT_GAP = 10
PORTRAIT_X = 40


def draw_backdrop(theme_index: int) -> None:
    theme = THEMES[theme_index]
    pyxel.cls(theme.ground)
    for y in range(0, 240, 8):
        for x in range((y // 8) % 2 * 8, SCREEN_WIDTH, 16):
            pyxel.pset(x + 3, y + 3, theme.speck)


def draw_garden_card(ram: Memory, garden: Garden) -> None:
    holes = garden.holes
    height = CARD_ROWS * THUMB_SCALE
    for index, hole in enumerate(holes):
        row, column = divmod(index, CARD_COLUMNS)
        in_row = min(CARD_COLUMNS, len(holes) - row * CARD_COLUMNS)
        left = (SCREEN_WIDTH - in_row * THUMB_WIDTH - (in_row - 1) * THUMB_GAP) // 2
        x, y = left + column * (THUMB_WIDTH + THUMB_GAP), CARD_TOP + row * (height + CARD_ROW_GAP)
        pyxel.rect(x - 2, y - 2, THUMB_WIDTH + 4, height + 4, INK)
        draw_thumb(hole, x, y, max(0, hole.rows - CARD_ROWS) // 2 * THUMB_SCALE, height)
        label = f"PAR {hole.par}"
        write(FONT, x + (THUMB_WIDTH - text_width(label, 1)) // 2, y + height + 5, label, GOLD, 1)


def draw_intro(ram: Memory) -> None:
    if ram[ENDLESS]:
        hole = hole_of(ram)
        draw_backdrop(hole.theme)
        write_centered(FONT, 30, "ENDLESS GARDENS", (GOLD, INK), 2)
        write_centered(FONT, 56, "SINK HOLE AFTER HOLE", (CREAM, INK), 1)
        write_centered(FONT, 68, "OUT OF STROKES ENDS THE RUN", (SKY, INK), 1)
        pyxel.rect((SCREEN_WIDTH - THUMB_WIDTH) // 2 - 2, THUMB_TOP - 2, THUMB_WIDTH + 4, THUMB_HEIGHT + 4, INK)
        draw_thumb(hole, (SCREEN_WIDTH - THUMB_WIDTH) // 2, THUMB_TOP, 0, THUMB_HEIGHT)
        return
    garden = GARDENS[min(ram[GARDEN], len(GARDENS) - 1)]
    draw_backdrop(garden.holes[0].theme)
    finale = ram[GARDEN] >= len(GARDENS) - 1
    heading = "THE FINALE" if finale else f"GARDEN {ram[GARDEN] + 1} OF {len(GARDENS) - 1}"
    write_centered(FONT, 22, heading, (GOLD, INK), 1)
    write_centered(FONT, 36, garden.name, (CREAM, INK), 2)
    write_centered(FONT, 58, garden.tagline, (SKY, INK), 1)
    write_centered(FONT, 72, f"TIME {stopwatch(triple(ram, TIMER))}", (STONE, INK), 1)
    draw_garden_card(ram, garden)
    scaled_sprite("Portrait", (PORTRAIT_X, 214 - ram[FRAME] // 15 % 2 * 2), 2)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    write(FONT, 30, y, GARDENS[index].name, CREAM, 1)
    text = stopwatch(triple(ram, SPLITS + index * SPLIT_SIZE))
    write(FONT, 226 - text_width(text, 1), y, text, LIME, 1)


def draw_win(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_backdrop(len(THEMES) - 1)
    pyxel.rect(16, 6, SCREEN_WIDTH - 32, 160, NIGHT)
    pyxel.rectb(16, 6, SCREEN_WIDTH - 32, 160, GOLD)
    write_centered(FONT, 12, "GOLDEN CUP, MUDDY FEET", (GOLD, INK), 1)
    write_centered(FONT, 26, stopwatch(triple(ram, TIMER)), (CREAM, INK), 2)
    strokes, par = word(ram, TOTAL_STROKES), word(ram, TOTAL_PAR)
    write_centered(FONT, 46, f"{strokes} STROKES  PAR {par}  {score_text(round_score(ram))}", (SKY, INK), 1)
    write_centered(FONT, 56, f"ACES {ram[ACES]}  HOPS {ram[HOPS]}  SPLASHES {ram[SPLASHES]}", (LIME, INK), 1)
    for index in range(len(GARDENS)):
        split_line(ram, index)
    write_centered(FONT, 146, f"RESTARTS {ram[BUSTS]}", (STONE, INK), 1)
    scaled_sprite("Portrait", (40, 36 - frame // 15 % 2), 2)
    scaled_sprite("Trophy", (SCREEN_WIDTH - 40, 36), 2)
    if not ram[MODE_TIMER] and frame // 30 % 2 == 0:
        write_centered(FONT, 224, "PRESS ENTER", (NIGHT, GOLD), 1)
