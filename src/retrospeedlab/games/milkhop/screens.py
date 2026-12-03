import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop.districts import DISTRICT_NAMES
from retrospeedlab.games.milkhop.draw import big_sprite, big_text, centered, facing, label, sprite, water
from retrospeedlab.games.milkhop.palette import (
    BRICK,
    INK,
    LEAF,
    MILK,
    MUSTARD,
    NIGHT,
    RIPPLE,
    ROOF,
    ROSE,
    STONE,
    WOOD,
)
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.milkhop.tuning import CENTER, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

BLINK = 16
NUMBER = 21
HOOK = "FULL CRATE, ONE POGO. MIND THE SWANS."
TITLE_INK = TitleInk(MILK, INK, MUSTARD)
SKY_HEIGHT = 128
HOUSES = ((0, 34, BRICK), (30, 46, ROOF), (62, 30, WOOD), (90, 52, BRICK), (126, 38, ROOF), (158, 44, STONE))
HOUSES_REPEAT = 192
HOUSE_WIDTH = 30
GABLE = 10
CANAL_TOP, CANAL_HEIGHT = 128, 22
QUAY_TOP = 150
BARGE_LOOP = 380
BARGE_SPEED = 2
HOP_CYCLE = 36
HOP_HEIGHT = 12
MILA_X = 112
SCALE = 2
SPLIT_TOP, SPLIT_GAP = 80, 10
SPLIT_NAME_X, SPLIT_TIME_X = 36, 160
PANEL_LEFT, PANEL_WIDTH = 16, 224


def house(x: int, height: int, color: int) -> None:
    top = CANAL_TOP - height
    pyxel.rect(x, top, HOUSE_WIDTH, height, color)
    pyxel.tri(x, top, x + HOUSE_WIDTH - 1, top, x + HOUSE_WIDTH // 2, top - GABLE, color)
    for row in range(top + 6, CANAL_TOP - 8, 10):
        for column in (x + 6, x + 18):
            pyxel.rect(column, row, 5, 6, MUSTARD if (row + column) % 3 else NIGHT)


def town(frame: int) -> None:
    pyxel.cls(INK)
    pyxel.rect(0, 0, SCREEN_WIDTH, SKY_HEIGHT, NIGHT)
    for index in range(SCREEN_WIDTH // HOUSES_REPEAT + 2):
        for x, height, color in HOUSES:
            house(index * HOUSES_REPEAT + x - frame // 4 % HOUSES_REPEAT, height, color)
    water(CANAL_TOP, CANAL_HEIGHT, frame // 3)
    barge_x = SCREEN_WIDTH - frame * BARGE_SPEED % BARGE_LOOP
    facing("Barge", barge_x, CANAL_TOP + 3, True)
    for x in range(0, SCREEN_WIDTH, TILE):
        sprite("Quay", x, QUAY_TOP)


def title_mila(frame: int) -> None:
    phase = frame % HOP_CYCLE
    lift = 4 * HOP_HEIGHT * phase * (HOP_CYCLE - phase) // (HOP_CYCLE * HOP_CYCLE)
    name = "Mila winding up" if phase < 3 or phase > HOP_CYCLE - 3 else "Mila hopping"
    height = 22 * SCALE
    pyxel.elli(MILA_X + 6, QUAY_TOP + 6, 20, 6, INK)
    big_sprite(name, MILA_X, QUAY_TOP + 10 - height - lift, SCALE)


def draw_title(ram: Memory) -> None:
    frame = word(ram, at.TITLE_CLOCK)
    town(frame)
    title_mila(frame)
    big_text(CENTER, LOGO_Y, "MILKHOP", (MILK, ROOF), 4)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel(top: int, height: int) -> None:
    pyxel.rect(PANEL_LEFT, top, PANEL_WIDTH, height, INK)
    pyxel.rectb(PANEL_LEFT, top, PANEL_WIDTH, height, STONE)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(DISTRICT_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, RIPPLE, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.DISTRICT_SPLITS + index * at.SPLIT_SIZE)), MILK, 1)


def draw_win(ram: Memory) -> None:
    town(ram[at.FRAME])
    panel(4, 166)
    big_text(CENTER, 10, "MILKHOP", (MILK, ROOF), 2)
    centered(CENTER, 30, "THE MARKET HAS ITS MILK.", LEAF, 1)
    big_text(CENTER, 44, stopwatch(triple(ram, at.TIMER)), (MUSTARD, INK), 3)
    draw_splits(ram)
    hops = f"HOPS {word(ram, at.HOPS)}  LONG HOPS {word(ram, at.LONG_HOPS)}"
    centered(CENTER, 154, f"{hops}  MISHAPS {word(ram, at.MISHAPS)}", ROSE, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 176, "ENTER: TITLE", MUSTARD, 1)


def draw_over(ram: Memory) -> None:
    town(ram[at.FRAME])
    panel(20, 140)
    big_text(CENTER, 30, "SOUR MILK", (ROSE, INK), 2)
    centered(CENTER, 62, "STREETS DELIVERED", RIPPLE, 1)
    big_text(CENTER, 76, str(word(ram, at.CLEARED)), (MUSTARD, INK), 3)
    centered(CENTER, 112, f"HOPS {word(ram, at.HOPS)}  LONG HOPS {word(ram, at.LONG_HOPS)}", MILK, 1)
    centered(CENTER, 124, f"TIME {stopwatch(triple(ram, at.TIMER))}", MILK, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 144, "ENTER: TITLE", MUSTARD, 1)
