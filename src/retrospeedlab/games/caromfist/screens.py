import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist.districts import DISTRICT_NAMES
from retrospeedlab.games.caromfist.draw import big_text, centered, label, shadow, sprite
from retrospeedlab.games.caromfist.palette import BRASS, CORAL, FOAM, FOG, INK, NIGHT, RUST, SLATE, WHITE
from retrospeedlab.games.caromfist.scenery import street_scene
from retrospeedlab.games.caromfist.sheet import FONT
from retrospeedlab.games.caromfist.tuning import CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

NUMBER = 17
HOOK = "PUNCH ONE. HIT THREE."
TITLE_INK = TitleInk(WHITE, INK, BRASS)
BLINK = 16
PANEL_TOP = 196
DEMO_FLOOR = 186
HERO_X = 40
FLIGHT_LEFT, FLIGHT_SPAN = 76, 140
SPIN_STEP = 45
SPLIT_TOP, SPLIT_GAP = 78, 10
SPLIT_NAME_X, SPLIT_TIME_X = 56, 160
BOUNCE_FLASH = 6
TITLE_PLATE = (20, 2, 216, 82)
RESULT_PLATE = (16, 4, 224, 180)


def pingpong(value: int, span: int) -> int:
    phase = value % (2 * span)
    return phase if phase < span else 2 * span - phase


def demo(clock: int) -> None:
    flight = pingpong(clock * 3, FLIGHT_SPAN)
    shadow(HERO_X + 10, DEMO_FLOOR, 14, INK)
    sprite("Tamsin launch" if flight < 24 else "Tamsin", HERO_X, DEMO_FLOOR - 24, False, 0)
    x = FLIGHT_LEFT + flight
    shadow(x + 10, DEMO_FLOOR, 12, INK)
    sprite("Deckhand", x, DEMO_FLOOR - 32, False, clock * SPIN_STEP % 360)
    sprite("Clacker", FLIGHT_LEFT + FLIGHT_SPAN + 20, DEMO_FLOOR - 12, True, 0)
    if flight in range(FLIGHT_SPAN - BOUNCE_FLASH, FLIGHT_SPAN + 1):
        centered(FLIGHT_LEFT + FLIGHT_SPAN + 12, DEMO_FLOOR - 44, "CAROM!", BRASS, 1)


def panel() -> None:
    pyxel.rect(0, PANEL_TOP, SCREEN_WIDTH, pyxel.height - PANEL_TOP, INK)
    pyxel.line(0, PANEL_TOP, SCREEN_WIDTH - 1, PANEL_TOP, SLATE)


def plate(box: tuple[int, int, int, int]) -> None:
    pyxel.rect(box[0], box[1], box[2], box[3], INK)
    pyxel.rectb(box[0], box[1], box[2], box[3], BRASS)


def draw_title(ram: Memory) -> None:
    clock = word(ram, at.TITLE_CLOCK)
    street_scene(clock // 2, ram[at.FRAME], 0)
    plate(TITLE_PLATE)
    big_text(CENTER, LOGO_Y + 4, "CAROMFIST", (BRASS, RUST), 3)
    demo(clock)
    panel()
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def night() -> None:
    pyxel.cls(NIGHT)
    for x in range(0, SCREEN_WIDTH, 24):
        pyxel.pset(x + x * 7 % 13, 20 + x * 11 % 50, FOG)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(DISTRICT_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, name, FOG, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.DISTRICT_SPLITS + index * at.SPLIT_SIZE)), FOAM, 1)


def stats(ram: Memory) -> str:
    return f"KOS {word(ram, at.KOS)}  CAROMS {word(ram, at.CAROMS)}  BEST CAROM {ram[at.BEST_CAROM]}"


def draw_win(ram: Memory) -> None:
    night()
    plate(RESULT_PLATE)
    big_text(CENTER, 8, "CAROMFIST", (BRASS, RUST), 2)
    centered(CENTER, 30, "THE HARBOR OWES TAMSIN A DRINK", FOAM, 1)
    big_text(CENTER, 44, stopwatch(triple(ram, at.TIMER)), (WHITE, INK), 3)
    draw_splits(ram)
    centered(CENTER, 144, stats(ram), FOG, 1)
    sprite("Tamsin launch", 220, 92, True, 0)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 158, "ENTER: TITLE", BRASS, 1)


def draw_over(ram: Memory) -> None:
    night()
    plate(RESULT_PLATE)
    big_text(CENTER, 30, "THE STREET WON", (CORAL, INK), 2)
    centered(CENTER, 64, "LOCKS CLEARED", FOG, 1)
    big_text(CENTER, 78, str(word(ram, at.CLEARED)), (BRASS, INK), 3)
    centered(CENTER, 116, stats(ram), FOG, 1)
    centered(CENTER, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", FOAM, 1)
    sprite("Tamsin hurt", CENTER - 10, 140, False, 90)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 172, "ENTER: TITLE", BRASS, 1)
