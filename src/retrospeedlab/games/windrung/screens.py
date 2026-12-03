import pyxel

from retrospeedlab.games.shared.clock import FRAMES_PER_SECOND, stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung.actorsview import draw_particles
from retrospeedlab.games.windrung.draw import big_sprite, big_text, centered, label, sprite
from retrospeedlab.games.windrung.overlays import draw_finale_band
from retrospeedlab.games.windrung.palette import DEEP, GOLD, INK, MIST, NIGHT, PALE, PEACH, SKY, WHITE
from retrospeedlab.games.windrung.sheet import FONT
from retrospeedlab.games.windrung.skies import SKY_NAMES
from retrospeedlab.games.windrung.titlescene import draw_scene
from retrospeedlab.games.windrung.tuning import (
    CENTER,
    FIELD_TOP,
    FINALE_FRAMES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    VIEW_WIDTH,
)

BLINK = 16
NUMBER = 23
HOOK = "NO RUDDER. JUST UP, DOWN AND THE WIND."
TITLE_INK = TitleInk(WHITE, INK, GOLD)
MARQUEE_HEIGHT = 64
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 16, 4, 224, 172
SPLIT_TOP, SPLIT_GAP = 78, 10
SPLIT_NAME_X, SPLIT_TIME_X = 40, 160
DAWN_BANDS = ((0, NIGHT), (40, DEEP), (80, SKY), (120, PALE), (150, PEACH))
SUN_Y = 90
SUN_SHIFT = 60
BALLOON_TOP = 72
SUN_RADIUS = 18
CLOUD_SPOTS = ((30, 186), (90, 194), (160, 188), (220, 196))
RISE = 40


def sky_backdrop() -> None:
    for top, color in DAWN_BANDS:
        pyxel.rect(0, top, SCREEN_WIDTH, SCREEN_HEIGHT - top, color)


def draw_title(ram: Memory) -> None:
    pyxel.cls(DEEP)
    pyxel.rect(0, 0, SCREEN_WIDTH, MARQUEE_HEIGHT, NIGHT)
    big_text(CENTER, LOGO_Y, "WINDRUNG", (GOLD, INK), 3)
    draw_scene(word(ram, at.TITLE_CLOCK))
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def draw_clouds(frame: int) -> None:
    for index, (x, y) in enumerate(CLOUD_SPOTS):
        drift = (x + frame // 4 + index * 13) % (SCREEN_WIDTH + 40) - 20
        pyxel.elli(drift - 18, y, 40, 14, WHITE)
        pyxel.elli(drift - 8, y - 6, 22, 12, WHITE)


def draw_finale(ram: Memory) -> None:
    sky_backdrop()
    elapsed = FINALE_FRAMES - ram[at.MODE_TIMER]
    pyxel.circ(CENTER + SUN_SHIFT, SUN_Y - min(RISE, elapsed // 4), SUN_RADIUS, GOLD)
    draw_clouds(ram[at.FRAME])
    sprite("Balloon", VIEW_WIDTH // 2 - 9, BALLOON_TOP - min(RISE, elapsed // 3))
    pyxel.camera(0, -FIELD_TOP)
    draw_particles(ram)
    pyxel.camera()
    draw_finale_band(ram)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(SKY_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, MIST, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.SKY_SPLITS + index * at.SPLIT_SIZE)), WHITE, 1)


def jet_seconds(ram: Memory) -> str:
    tenths = word(ram, at.JET_FRAMES) * 10 // FRAMES_PER_SECOND
    return f"{tenths // 10}.{tenths % 10}S"


def draw_win(ram: Memory) -> None:
    pyxel.cls(INK)
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, NIGHT)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, SKY)
    centered(CENTER, 10, "WINDRUNG", GOLD, 2)
    centered(CENTER, 30, "POSTMARKED: THE EYE OF THE STORM.", WHITE, 1)
    big_text(CENTER, 44, stopwatch(triple(ram, at.TIMER)), (WHITE, INK), 3)
    draw_splits(ram)
    centered(CENTER, 146, f"POPS {ram[at.POPS]}   JETSTREAM {jet_seconds(ram)}", PALE, 1)
    big_sprite("Balloon", 208, 90, 2)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 162, "ENTER: TITLE", GOLD, 1)


def draw_over(ram: Memory) -> None:
    pyxel.cls(NIGHT)
    centered(CENTER, 30, "OUT OF BALLOONS", PEACH, 2)
    centered(CENTER, 64, "LETTERS DELIVERED", MIST, 1)
    big_text(CENTER, 78, str(word(ram, at.CLEARED)), (GOLD, INK), 3)
    centered(CENTER, 116, f"POPS {ram[at.POPS]}   JETSTREAM {jet_seconds(ram)}", PALE, 1)
    centered(CENTER, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", WHITE, 1)
    sprite("Basket", CENTER - 4, 164)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 146, "ENTER: TITLE", GOLD, 1)
