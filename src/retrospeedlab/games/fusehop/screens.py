import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop.actorsview import draw_particles
from retrospeedlab.games.fusehop.draw import big_sprite, big_text, cavern, centered, label, sprite
from retrospeedlab.games.fusehop.mines import MINE_NAMES
from retrospeedlab.games.fusehop.overlays import draw_finale_band
from retrospeedlab.games.fusehop.palette import (
    CLAY,
    CREAM,
    DEEP,
    ICE,
    INK,
    MINT,
    OCHRE,
    ROCKY,
    RUST,
    SHADOW,
    SKY,
    STONE,
    TEAL,
)
from retrospeedlab.games.fusehop.sheet import FONT
from retrospeedlab.games.fusehop.titlescene import draw_scene
from retrospeedlab.games.fusehop.tuning import CENTER, FINALE_FRAMES, SCREEN_HEIGHT, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 20
HOOK = "LIGHT IT. STAND CLOSE. FLY."
TITLE_INK = TitleInk(CREAM, INK, OCHRE)
PANEL_LEFT, PANEL_WIDTH = 16, 224
BLINK = 16
SPLIT_TOP, SPLIT_GAP = 80, 10
SPLIT_NAME_X, SPLIT_TIME_X = 36, 162
SKY_BANDS = ((0, TEAL), (24, SKY), (48, ICE))
HORIZON = 72
SUN_RADIUS = 16
SHAFT_X, SHAFT_WIDTH = CENTER - 14, 28
LIFT_RISE = 44
HEADFRAME_TOP = 30


def draw_title(ram: Memory) -> None:
    cavern()
    big_text(CENTER, LOGO_Y, "KICKBACK", (OCHRE, INK), 3)
    draw_scene(word(ram, at.TITLE_CLOCK))
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel(top: int, height: int) -> None:
    pyxel.rect(PANEL_LEFT, top, PANEL_WIDTH, height, INK)
    pyxel.rectb(PANEL_LEFT, top, PANEL_WIDTH, height, CLAY)


def draw_surface(frame: int) -> None:
    for top, color in SKY_BANDS:
        pyxel.rect(0, top, SCREEN_WIDTH, HORIZON - top, color)
    pyxel.circ(CENTER + 70, HORIZON - 6, SUN_RADIUS + frame // BLINK % 2, CREAM)
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, SCREEN_HEIGHT - HORIZON, DEEP)
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, 6, ROCKY)
    for x in range(0, SCREEN_WIDTH, 10):
        pyxel.line(x, HORIZON + 6, x + 4, HORIZON + 14, SHADOW)
    pyxel.rect(SHAFT_X, HORIZON, SHAFT_WIDTH, SCREEN_HEIGHT - HORIZON, INK)
    pyxel.line(SHAFT_X - 4, HEADFRAME_TOP, SHAFT_X - 4, HORIZON, CLAY)
    pyxel.line(SHAFT_X + SHAFT_WIDTH + 3, HEADFRAME_TOP, SHAFT_X + SHAFT_WIDTH + 3, HORIZON, CLAY)
    pyxel.line(SHAFT_X - 4, HEADFRAME_TOP, SHAFT_X + SHAFT_WIDTH + 3, HEADFRAME_TOP, CLAY)
    pyxel.circb(CENTER, HEADFRAME_TOP, 6, OCHRE)


def draw_finale(ram: Memory) -> None:
    draw_surface(ram[at.FRAME])
    rise = min(LIFT_RISE, (FINALE_FRAMES - ram[at.MODE_TIMER]) // 2)
    top = HORIZON + LIFT_RISE - rise - TILE
    pyxel.line(CENTER, HEADFRAME_TOP, CENTER, top, STONE)
    sprite("Lift", CENTER - TILE // 2, top)
    sprite("Ottie down", CENTER - 7, top + 1)
    draw_particles(ram)
    draw_finale_band(ram)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(MINE_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, STONE, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.MINE_SPLITS + index * at.SPLIT_SIZE)), CREAM, 1)


def draw_win(ram: Memory) -> None:
    cavern()
    panel(4, 170)
    write_centered(FONT, 10, "KICKBACK", (OCHRE, INK), 2)
    centered(CENTER, 30, "UP TOP, SOOTY AND GRINNING", MINT, 1)
    big_text(CENTER, 44, stopwatch(triple(ram, at.TIMER)), (CREAM, INK), 3)
    draw_splits(ram)
    stats = f"CRATES {word(ram, at.CRATES_BLOWN)}  HOPS {word(ram, at.HOPS)}  FOES {word(ram, at.FOES_BLOWN)}"
    centered(CENTER, 146, stats, ICE, 1)
    big_sprite("Ottie down", 216, 100, 2)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 162, "ENTER: TITLE", OCHRE, 1)


def draw_over(ram: Memory) -> None:
    cavern()
    panel(20, 160)
    write_centered(FONT, 30, "THE LAMP WENT OUT", (RUST, INK), 2)
    centered(CENTER, 64, "CHAMBERS CLEARED", STONE, 1)
    big_text(CENTER, 78, str(word(ram, at.CLEARED)), (OCHRE, INK), 3)
    centered(CENTER, 116, f"CRATES {word(ram, at.CRATES_BLOWN)}  HOPS {word(ram, at.HOPS)}", ICE, 1)
    centered(CENTER, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", CREAM, 1)
    sprite("Ottie down", CENTER - 7, 160)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 146, "ENTER: TITLE", OCHRE, 1)
