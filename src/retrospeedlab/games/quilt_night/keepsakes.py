import pyxel

from retrospeedlab.games.quilt_night.cast import CLOSE, HERO, act, blit, heart, pincushion, pose
from retrospeedlab.games.quilt_night.codes import PATTERNS
from retrospeedlab.games.quilt_night.palette import CREAM, GOLD, MOON, NIGHT, OCHRE, PLUM, ROSE, RUST, SKY, WOOD
from retrospeedlab.games.quilt_night.sampler import sampler
from retrospeedlab.games.shared.cutscene import Move

TABLE_TOP = 168
FRAME = (88, 50, 80, 96)
BLINK_EVERY, BLINK_FRAMES = 70, 6
HEART_FROM = 80
CANDLE = (206, TABLE_TOP)
STARS = tuple(((index * 67) % 256, (index * 29) % 150 + 6) for index in range(24))
QUILT_SPOT = (128, 104)
CUSHION = (128, 150, 30)
WIGGLES, POPS = 60, 84
UP_SPOT = (164, 96)
BODKIN_MOVES = (
    pose(("Bodkin",), (128, 140), (0, WIGGLES), CLOSE),
    Move(("Bodkin",), 8, (128, 140), UP_SPOT, WIGGLES, POPS, 30, False, CLOSE),
)
GIFT_FROM, THREADED = 40, 96
NEEDLE_UP = Move(("Bodkin",), 8, (210, 170), (168, 120), GIFT_FROM, THREADED, 10, False, HERO)
HAND = (108, 150)


def candle(x: int, y: int, clock: int) -> None:
    pyxel.rect(x - 3, y - 20, 7, 20, CREAM)
    flame = 3 + clock // 5 % 2
    pyxel.elli(x - 2, y - 20 - flame * 2, 5, flame * 2, GOLD)
    pyxel.pset(x, y - 22, OCHRE)


def photo(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.rect(0, TABLE_TOP, pyxel.width, 200 - TABLE_TOP, WOOD)
    x, y, width, height = FRAME
    pyxel.rect(x, y, width, height, OCHRE)
    pyxel.rect(x + 5, y + 5, width - 10, height - 10, SKY)
    pyxel.rect(x + width // 2 - 6, y + height, 12, TABLE_TOP - y - height, OCHRE)
    blit("Clem", x + width // 2, y + height - 20, False, 6)
    if clock % BLINK_EVERY < BLINK_FRAMES:
        pyxel.rect(x + 22, y + 52, 36, 6, CREAM)
    if clock >= HEART_FROM:
        heart(x + width - 14, y + 18 - (clock - HEART_FROM) // 12 % 4, ROSE)
    candle(*CANDLE, clock)


def stars(clock: int) -> None:
    for index, (x, y) in enumerate(STARS):
        if (clock // 8 + index) % 7:
            pyxel.pset(x, y, MOON if index % 3 else CREAM)


def bare_quilt(clock: int) -> None:
    pyxel.cls(NIGHT)
    stars(clock)
    pyxel.circ(220, 34, 12, MOON)
    pyxel.circ(225, 30, 10, NIGHT)
    sampler(*QUILT_SPOT, 1.0, 0, clock)


def cushion(clock: int) -> None:
    pyxel.cls(NIGHT)
    stars(clock)
    pyxel.rect(0, TABLE_TOP, pyxel.width, 200 - TABLE_TOP, WOOD)
    x, y, radius = CUSHION
    pincushion(x, y, radius)
    for pin, (px, py) in enumerate(((104, 132), (150, 128), (140, 160), (112, 158))):
        blit("Pin", px, py, pin % 2 == 1, HERO)
    wiggle = round(pyxel.sin(clock * 12) * 3) if clock < WIGGLES else 0
    for move in BODKIN_MOVES:
        if move.shown(clock):
            bx, by = move.place(clock)
            blit("Bodkin", bx + wiggle, by, False, CLOSE)
    if clock >= POPS:
        bob = round(pyxel.sin(clock * 4) * 3)
        blit("Bodkin", UP_SPOT[0], UP_SPOT[1] + bob, False, CLOSE)
        pyxel.line(UP_SPOT[0] - 1, UP_SPOT[1] - 42 + bob, x + 8, y - 8, RUST)


def gold_thread(clock: int) -> None:
    pyxel.cls(PLUM)
    pyxel.rect(0, 40, 90, 140, ROSE)
    pyxel.dither(0.5)
    pyxel.rect(90, 40, 60, 140, ROSE)
    pyxel.dither(1.0)
    blit("Gran laugh" if clock >= GIFT_FROM else "Gran awake", 92, 186, False, 4)
    sampler(96, 170, 0.45, PATTERNS, clock)
    act(NEEDLE_UP, clock)
    if clock >= THREADED:
        bob = round(pyxel.sin(clock * 4) * 2)
        blit("Bodkin", 168, 120 + bob, False, HERO)
        pyxel.line(*HAND, 167, 120 + bob - 28, GOLD)
        if clock // 6 % 2:
            pyxel.pset(167, 120 + bob - 30, CREAM)
