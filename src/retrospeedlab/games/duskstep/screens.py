import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep.bandview import backdrop
from retrospeedlab.games.duskstep.campaign import ROUTE_NAMES
from retrospeedlab.games.duskstep.codes import LAYERS, MIDNIGHT
from retrospeedlab.games.duskstep.draw import big_sprite, big_text, centered, label, tile, tinted
from retrospeedlab.games.duskstep.palette import CREAM, DUSK, FOX, INK, LEAF, MOON, ROSE, STONE, SUN
from retrospeedlab.games.duskstep.sheet import FONT
from retrospeedlab.games.duskstep.street import FLOOR_ROW
from retrospeedlab.games.duskstep.tuning import BAND_TOPS, CENTER, SCREEN_HEIGHT, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import HOOK_Y, LOGO_Y, TitleInk, draw_title_text

BLINK = 16
SCROLL = 2
STRIDE_EVERY = 4
NUMBER = 24
HOOK = "ONE STREET, TWICE: NOON AND MIDNIGHT"
TITLE_INK = TitleInk(CREAM, INK, SUN)
TITLE_FLOOR = 198
FOX_X = 104
SCALE = 2
SPLIT_TOP, SPLIT_GAP = 80, 10
SPLIT_NAME_X, SPLIT_TIME_X = 36, 164
PANEL_LEFT, PANEL_WIDTH = 16, 224


def street(frame: int) -> None:
    pyxel.cls(INK)
    drift = frame * SCROLL
    for band in LAYERS:
        top = BAND_TOPS[band]
        backdrop(band, drift, frame)
        for x in range(-(drift % TILE), SCREEN_WIDTH, TILE):
            tile("Rooftop", x, top + FLOOR_ROW * TILE, band == MIDNIGHT)


def title_fox(frame: int) -> None:
    name = "Vesper running" if frame // STRIDE_EVERY % 2 else "Vesper striding"
    big_sprite(name, FOX_X, TITLE_FLOOR - TILE * SCALE, SCALE)
    pyxel.dither(0.5)
    tinted(name, FOX_X + 8, BAND_TOPS[MIDNIGHT] + (FLOOR_ROW - 1) * TILE, MOON)
    pyxel.dither(1.0)


def boxed(y: int, text: str, color: int) -> None:
    width = len(text) * 6 + 8
    pyxel.rect(CENTER - width // 2, y - 2, width, 11, INK)
    centered(CENTER, y, text, color, 1)


def draw_title(ram: Memory) -> None:
    frame = word(ram, at.TITLE_CLOCK)
    street(frame)
    pyxel.rect(0, TITLE_FLOOR, SCREEN_WIDTH, SCREEN_HEIGHT - TITLE_FLOOR, INK)
    pyxel.line(0, TITLE_FLOOR, SCREEN_WIDTH - 1, TITLE_FLOOR, DUSK)
    title_fox(frame)
    big_text(CENTER, LOGO_Y, "DUSKSTEP", (FOX, INK), 4)
    width = len(HOOK) * 6 + 8
    pyxel.rect(CENTER - width // 2, HOOK_Y - 2, width, 11, INK)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel(top: int, height: int) -> None:
    pyxel.rect(PANEL_LEFT, top, PANEL_WIDTH, height, INK)
    pyxel.rectb(PANEL_LEFT, top, PANEL_WIDTH, height, DUSK)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(ROUTE_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, MOON, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.ROUTE_SPLITS + index * at.SPLIT_SIZE)), CREAM, 1)


def stats(ram: Memory) -> str:
    return f"JUMPS {word(ram, at.JUMPS)}  STEPS {word(ram, at.SWAPS)}  STUMBLES {word(ram, at.STUMBLES)}"


def draw_win(ram: Memory) -> None:
    street(ram[at.FRAME])
    panel(4, 166)
    big_text(CENTER, 10, "DUSKSTEP", (FOX, INK), 2)
    centered(CENTER, 30, "THE MAGPIE PAYS THE POSTAGE.", LEAF, 1)
    big_text(CENTER, 44, stopwatch(triple(ram, at.TIMER)), (SUN, INK), 3)
    draw_splits(ram)
    centered(CENTER, 146, stats(ram), ROSE, 1)
    centered(CENTER, 157, f"BEST PACE {ram[at.BEST_COMBO]}", STONE, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        boxed(178, "ENTER: TITLE", SUN)


def draw_over(ram: Memory) -> None:
    street(ram[at.FRAME])
    panel(20, 140)
    big_text(CENTER, 30, "STREET CLOSED", (ROSE, INK), 2)
    centered(CENTER, 62, "CHECKPOINTS PASSED", MOON, 1)
    big_text(CENTER, 76, str(word(ram, at.CLEARED)), (SUN, INK), 3)
    centered(CENTER, 112, stats(ram), CREAM, 1)
    centered(CENTER, 124, f"TIME {stopwatch(triple(ram, at.TIMER))}", CREAM, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        boxed(144, "ENTER: TITLE", SUN)
