import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.draw import big_sprite, big_text, centered, curled_tatu, label
from retrospeedlab.games.tiltknight.palette import BRASS, GOLD, INK, MINT, MIST, ORANGE, RED, SKY, SLATE, STONE, WHITE
from retrospeedlab.games.tiltknight.sheet import FONT
from retrospeedlab.games.tiltknight.tables import FLOOR_NAMES
from retrospeedlab.games.tiltknight.tableview import draw_walls_outside
from retrospeedlab.games.tiltknight.tuning import CENTER

BLINK = 16
NUMBER = 22
HOOK = "CURL UP. GET FLIPPED. CLIMB THE TOWER."
TITLE_INK = TitleInk(WHITE, INK, GOLD)
TOWER_LEFT, TOWER_WIDTH = 92, 72
TOWER_TOP, TOWER_BOTTOM = 106, 194
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 16, 4, 224, 182
STOREYS = 7
BALL_SWING, BALL_DROP = 52, 76
SPLIT_TOP, SPLIT_GAP = 80, 10
SPLIT_NAME_X, SPLIT_TIME_X = 56, 160
ROLL_EVERY = 4


def pingpong(value: int, span: int) -> int:
    phase = value % (2 * span)
    return phase if phase < span else 2 * span - phase


def draw_tower(clock: int) -> None:
    height = (TOWER_BOTTOM - TOWER_TOP) // STOREYS
    pyxel.tri(TOWER_LEFT - 4, TOWER_TOP, TOWER_LEFT + TOWER_WIDTH + 4, TOWER_TOP, CENTER, TOWER_TOP - 18, RED)
    pyxel.rect(TOWER_LEFT, TOWER_TOP, TOWER_WIDTH, TOWER_BOTTOM - TOWER_TOP, SLATE)
    for storey in range(STOREYS):
        y = TOWER_TOP + storey * height
        pyxel.rectb(TOWER_LEFT, y, TOWER_WIDTH, height + 1, STONE)
        for window in (TOWER_LEFT + 10, TOWER_LEFT + TOWER_WIDTH - 18):
            pyxel.rect(window, y + 4, 8, height - 7, GOLD if (storey + clock // 30) % 3 == 0 else INK)
    pyxel.circ(CENTER, TOWER_TOP - 6, 4, GOLD)
    x = TOWER_LEFT + 10 + pingpong(clock * 2, BALL_SWING)
    y = TOWER_TOP + 4 + pingpong(clock * 3, BALL_DROP)
    curled_tatu(x + 3, y + 3, clock // ROLL_EVERY)
    big_sprite("Sir Tatu", TOWER_LEFT + TOWER_WIDTH + 10, TOWER_BOTTOM - 48, 3)


def draw_title(ram: Memory) -> None:
    draw_walls_outside()
    big_text(CENTER, LOGO_Y, "TILTKNIGHT", (GOLD, BRASS), 3)
    draw_tower(word(ram, at.TITLE_CLOCK))
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel() -> None:
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, INK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, SLATE)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(FLOOR_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, MIST, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.FLOOR_SPLITS + index * at.SPLIT_SIZE)), SKY, 1)


def draw_win(ram: Memory) -> None:
    draw_walls_outside()
    panel()
    write_centered(FONT, 10, "TILTKNIGHT", (GOLD, BRASS), 2)
    centered(CENTER, 30, "BELL CRACKED. SIR TATU UNCURLS.", MINT, 1)
    big_text(CENTER, 46, stopwatch(triple(ram, at.TIMER)), (WHITE, INK), 3)
    draw_splits(ram)
    stats = f"DROPS {word(ram, at.DROPS)}  NUDGES {word(ram, at.NUDGES)}  BUMPS {word(ram, at.BUMPS)}"
    centered(CENTER, 156, stats, MIST, 1)
    big_sprite("Sir Tatu", 206, 96, 2)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 170, "ENTER: TITLE", GOLD, 1)


def draw_over(ram: Memory) -> None:
    draw_walls_outside()
    panel()
    write_centered(FONT, 30, "TOO DIZZY TO ROLL", (RED, INK), 2)
    centered(CENTER, 64, "FLOORS CLIMBED", MIST, 1)
    big_text(CENTER, 78, str(word(ram, at.CLEARED)), (GOLD, INK), 3)
    centered(CENTER, 116, f"BUMPS {word(ram, at.BUMPS)}  NUDGES {word(ram, at.NUDGES)}", MIST, 1)
    centered(CENTER, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", SKY, 1)
    big_sprite("Sir Tatu", CENTER - 16, 136, 2)
    pyxel.line(CENTER - 30, 166, CENTER + 30, 166, ORANGE)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 180, "ENTER: TITLE", GOLD, 1)
