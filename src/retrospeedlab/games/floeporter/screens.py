import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter.draw import big_sprite, big_text, centered, label, sea
from retrospeedlab.games.floeporter.floes import FLOE_NAMES, FLOES
from retrospeedlab.games.floeporter.palette import (
    AURORA,
    FROST,
    GREEN,
    INK,
    NIGHT,
    RED,
    ROPE,
    SLATE,
    STONE,
    WAVE,
    WHITE,
)
from retrospeedlab.games.floeporter.sheet import FONT
from retrospeedlab.games.floeporter.tuning import CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 18
HOOK = "CRATES SLIDE. ICE CRACKS. THINK FIRST."
TITLE_INK = TitleInk(WHITE, INK, ROPE)
BLINK = 16
SKY_HEIGHT = 112
STARS = ((14, 60), (40, 92), (66, 70), (98, 100), (130, 64), (160, 88), (190, 58), (214, 96), (240, 74), (24, 104))
AURORA_BANDS = ((AURORA, 82, 8), (GREEN, 90, 6))
AURORA_STEP = 3
AURORA_WAVE = 40
CURTAIN = 8
CURTAIN_WAVE = 12
SCALE = 2
BIG_TILE = 16 * SCALE
FLOE_LEFT, FLOE_TOP = 32, 120
FLOE_TILES = ("Ice", "Ice", "Thin ice", "Ice", "Ice", "Dock")
CLIFF = 6
CYCLE = 200
PUSH_FRAMES = 16
SLIDE_SPEED = 4
SPLIT_TOP, SPLIT_GAP = 82, 10
SPLIT_NAME_X, SPLIT_TIME_X = 40, 132
PANEL_LEFT, PANEL_WIDTH = 20, 216


def ripple(value: int, span: int) -> int:
    phase = value % (2 * span)
    return phase if phase < span else 2 * span - phase


def sky(frame: int) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, SKY_HEIGHT, NIGHT)
    for index, (x, y) in enumerate(STARS):
        pyxel.pset(x, y, WHITE if (frame // 20 + index) % 3 else SLATE)
    for color, base, swing in AURORA_BANDS:
        for x in range(0, SCREEN_WIDTH, AURORA_STEP):
            y = base + ripple(x + frame // 2, AURORA_WAVE) * swing // AURORA_WAVE
            height = CURTAIN + ripple(x * 3 + frame, CURTAIN_WAVE) * CURTAIN // CURTAIN_WAVE
            pyxel.line(x, y, x, y + height, color)
    pyxel.line(0, SKY_HEIGHT, SCREEN_WIDTH - 1, SKY_HEIGHT, WAVE)


def crate_x(frame: int) -> int:
    phase = frame % CYCLE
    start = FLOE_LEFT + BIG_TILE
    end = FLOE_LEFT + (len(FLOE_TILES) - 1) * BIG_TILE
    return start if phase < PUSH_FRAMES else min(end, start + (phase - PUSH_FRAMES) * SLIDE_SPEED)


def scene(frame: int) -> None:
    width = len(FLOE_TILES) * BIG_TILE
    pyxel.rect(FLOE_LEFT, FLOE_TOP + BIG_TILE, width, CLIFF, SLATE)
    bottom = FLOE_TOP + BIG_TILE + CLIFF - 1
    pyxel.line(FLOE_LEFT, bottom, FLOE_LEFT + width - 1, bottom, STONE)
    for index, name in enumerate(FLOE_TILES):
        big_sprite(name, FLOE_LEFT + index * BIG_TILE, FLOE_TOP, SCALE)
    docked = crate_x(frame) == FLOE_LEFT + (len(FLOE_TILES) - 1) * BIG_TILE
    big_sprite("Docked crate" if docked else "Crate", crate_x(frame), FLOE_TOP, SCALE)
    lean = 2 if frame % CYCLE < PUSH_FRAMES else 0
    big_sprite("Ilka side", FLOE_LEFT + lean, FLOE_TOP - 2, SCALE)


def draw_title(ram: Memory) -> None:
    frame = word(ram, at.TITLE_CLOCK)
    sea(frame)
    sky(frame)
    big_text(CENTER, LOGO_Y, "FLOEPORTER", (WHITE, WAVE), 3)
    scene(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel(top: int, height: int) -> None:
    pyxel.rect(PANEL_LEFT, top, PANEL_WIDTH, height, INK)
    pyxel.rectb(PANEL_LEFT, top, PANEL_WIDTH, height, SLATE)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(FLOE_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, FROST, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.FLOE_SPLITS + index * at.SPLIT_SIZE)), WHITE, 1)


def draw_win(ram: Memory) -> None:
    sea(ram[at.FRAME])
    panel(4, 182)
    big_text(CENTER, 10, "FLOEPORTER", (WHITE, WAVE), 2)
    centered(CENTER, 30, "THE SEA GOT NOTHING.", GREEN, 1)
    big_text(CENTER, 46, stopwatch(triple(ram, at.TIMER)), (ROPE, INK), 3)
    draw_splits(ram)
    rooms = sum(len(floe.rooms) for floe in FLOES)
    stats = f"MOVES {word(ram, at.TOTAL_MOVES)}  UNDOS {word(ram, at.UNDOS)}  PARS {ram[at.PARS_MET]}/{rooms}"
    centered(CENTER, 156, stats, FROST, 1)
    big_sprite("Ilka front", 192, 96, SCALE)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 172, "ENTER: TITLE", ROPE, 1)


def draw_over(ram: Memory) -> None:
    sea(ram[at.FRAME])
    panel(20, 150)
    big_text(CENTER, 30, "THE FLOE MELTED", (RED, INK), 2)
    centered(CENTER, 62, "ROOMS CLEARED", FROST, 1)
    big_text(CENTER, 76, str(word(ram, at.CLEARED)), (ROPE, INK), 3)
    centered(CENTER, 112, f"MOVES {word(ram, at.TOTAL_MOVES)}  UNDOS {word(ram, at.UNDOS)}", FROST, 1)
    centered(CENTER, 124, f"TIME {stopwatch(triple(ram, at.TIMER))}", WHITE, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 150, "ENTER: TITLE", ROPE, 1)
