import pyxel

from retrospeedlab.games.floeporter.cast import CLOSE, WIDE, act, blit, hearts, move, notes
from retrospeedlab.games.floeporter.coldstore import labelled
from retrospeedlab.games.floeporter.palette import CLEAR_KEY, FROST, INK, NIGHT, PLANK, RED, ROPE, STONE, WHITE, WOOD
from retrospeedlab.games.floeporter.screens import sky
from retrospeedlab.games.floeporter.sheet import spot
from retrospeedlab.games.floeporter.skerry import snow
from retrospeedlab.games.shared.cutscene import Move

FLOOR = 176
SHAKE_EVERY = 4
JAR_SPOT = (140, 170)
PAPER_X, PAPER_Y = 172, 58
BOW_EVERY, SQUEAKS = 10, (40, 100, 150)
FIDDLE_TILT = -50
DOOR_X, DOOR_Y, DOOR_WIDTH, STEP_Y = 132, 86, 34, 160
KNOCKS, KNOCK_FRAMES = (0, 10, 40, 50), 6
OPENS, GLAD, SHINES = 64, 96, 110
VISIT_MOVES = (
    move(("Ilka side", "Ilka walk"), (20, STEP_Y), (76, STEP_Y), (0, 40)),
    Move(("Ilka side",), 4, (76, STEP_Y), (76, STEP_Y), 40, GLAD, 0, False, WIDE),
    Move(("Ilka cheer",), 4, (76, STEP_Y), (76, STEP_Y), GLAD, 256, 0, False, WIDE),
)


def cottage_wall(window_left: int, clock: int) -> None:
    pyxel.cls(WOOD)
    for x in range(0, pyxel.width, 18):
        pyxel.line(x, 0, x, FLOOR, PLANK)
    pyxel.rect(window_left, 50, 56, 48, NIGHT)
    pyxel.clip(window_left, 50, 56, 48)
    sky(clock)
    pyxel.clip()
    pyxel.rectb(window_left - 2, 48, 60, 52, INK)
    pyxel.rect(window_left + 27, 50, 3, 48, PLANK)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, PLANK)
    for y in range(FLOOR + 8, pyxel.height, 8):
        pyxel.line(0, y, pyxel.width, y, WOOD)


def paper() -> None:
    pyxel.rect(PAPER_X, PAPER_Y, 40, 52, WHITE)
    pyxel.rectb(PAPER_X, PAPER_Y, 40, 52, FROST)
    pyxel.circ(PAPER_X + 20, PAPER_Y + 2, 2, RED)
    blit("Fiddle", PAPER_X + 20, PAPER_Y + 48, False, WIDE)


def savings(clock: int) -> None:
    cottage_wall(28, clock)
    paper()
    shaking = clock // SHAKE_EVERY % 2 if clock >= 30 else 0
    blit("Sami glad" if clock >= 120 else "Sami", 104, FLOOR, False, CLOSE)
    lift = shaking * 4
    blit("Jar shake" if shaking else "Jar", JAR_SPOT[0], JAR_SPOT[1] - lift, False, WIDE)
    pyxel.line(122, 160, JAR_SPOT[0] - 14, JAR_SPOT[1] - 16 - lift, NIGHT)
    for side in (-1, 1):
        pyxel.rect(JAR_SPOT[0] + side * 13 - 2, JAR_SPOT[1] - 16 - lift, 5, 5, PLANK)
        pyxel.rectb(JAR_SPOT[0] + side * 13 - 2, JAR_SPOT[1] - 16 - lift, 5, 5, NIGHT)
        if shaking and clock % 12 < 4:
            pyxel.line(JAR_SPOT[0] + side * 20, 136, JAR_SPOT[0] + side * 28, 128, ROPE)


def fiddle(x: int, y: int, clock: int) -> None:
    placement = spot("Fiddle")
    pyxel.blt(x - 8, y - 8, placement.bank, placement.x, placement.y, 16, 16, CLEAR_KEY, rotate=FIDDLE_TILT, scale=WIDE)
    reach = round(pyxel.sin(clock * 360 / BOW_EVERY / 2) * 8)
    pyxel.line(x - 12 + reach, y + 14, x + 20 + reach, y - 6, WHITE)
    pyxel.line(x - 12 + reach, y + 15, x + 20 + reach, y - 5, FROST)


def first_song(clock: int) -> None:
    cottage_wall(176, clock)
    labelled(66, FLOOR, WIDE, "12")
    listening = "Ilka cheer" if clock >= 170 else "Ilka front"
    blit(listening, 66, FLOOR - 32 - (clock // 30 % 2), False, WIDE)
    blit("Sami glad", 140, FLOOR, False, CLOSE)
    fiddle(108, 158, clock)
    notes(150, 112, clock - 12, 18)
    for squeak in SQUEAKS:
        if squeak <= clock < squeak + 8:
            pyxel.line(112, 116, 106, 108, RED)
            pyxel.line(118, 112, 118, 102, RED)
    hearts(70, 120, clock - 120)


def knocks(clock: int) -> None:
    for knock in KNOCKS:
        if knock <= clock < knock + KNOCK_FRAMES:
            for line in range(3):
                pyxel.line(
                    DOOR_X - 6, DOOR_Y + 20 + line * 8, DOOR_X - 12 - (clock - knock), DOOR_Y + 16 + line * 10, WHITE
                )


def doorstep(clock: int) -> None:
    pyxel.cls(NIGHT)
    snow(clock, 0)
    pyxel.rect(104, 40, 152, STEP_Y - 40, WOOD)
    for x in range(110, pyxel.width, 12):
        pyxel.line(x, 40, x, STEP_Y, PLANK)
    pyxel.rect(104, 40, 5, STEP_Y - 40, PLANK)
    pyxel.rect(200, 66, 36, 30, INK)
    pyxel.rect(202, 68, 32, 26, ROPE)
    pyxel.rect(217, 68, 2, 26, WOOD)
    pyxel.rect(202, 80, 32, 2, WOOD)
    pyxel.rect(DOOR_X - 3, DOOR_Y - 3, DOOR_WIDTH + 6, STEP_Y - DOOR_Y + 3, INK)
    pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, STEP_Y - DOOR_Y, ROPE if clock >= OPENS else STONE)
    pyxel.rect(0, STEP_Y, pyxel.width, pyxel.height - STEP_Y, WHITE)
    pyxel.rect(DOOR_X - 8, STEP_Y, DOOR_WIDTH + 16, 6, FROST)
    for drift in range(6):
        x = drift * 47 % pyxel.width
        pyxel.line(x, STEP_Y + 12 + drift * 9, x + 24, STEP_Y + 12 + drift * 9, FROST)
    if clock >= OPENS:
        blit("Sami glad" if clock >= GLAD else "Sami", DOOR_X + DOOR_WIDTH // 2, STEP_Y, False, WIDE)
    knocks(clock)
    labelled(DOOR_X - 20, STEP_Y + 4, WIDE, "12")
    for each in VISIT_MOVES:
        act(each, clock)
    if SHINES <= clock < SHINES + 40 and clock // 4 % 2:
        for dx, dy in ((-18, -30), (14, -26), (0, -40)):
            pyxel.pset(DOOR_X - 20 + dx, STEP_Y + dy, WHITE)
            pyxel.circb(DOOR_X - 20 + dx, STEP_Y + dy, 2, ROPE)
    if clock >= GLAD:
        hearts(DOOR_X + DOOR_WIDTH // 2, STEP_Y - 40, clock - GLAD)
    snow(clock + 31, 140)
