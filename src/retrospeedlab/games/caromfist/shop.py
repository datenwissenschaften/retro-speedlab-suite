import pyxel

from retrospeedlab.games.caromfist.cast import HERO, accordion, blit, notes
from retrospeedlab.games.caromfist.draw import centered
from retrospeedlab.games.caromfist.palette import BARK, BRASS, FOAM, NIGHT, SEA, STEEL, WHITE, WOOD

COUNTER_TOP, FLOOR = 120, 164
TILE = 12
BOARD = (16, 26, 104, 30)
WINDOW = (136, 30, 50, 50)
DOOR = (198, 76, 36, FLOOR - 76)
FRYER = (24, 100, 40, 20)
MA_SPOT = (96, 142)
SQUEEZE_SPEED = 9


def fryer(hot: bool, clock: int) -> None:
    x, y, width, height = FRYER
    pyxel.rect(x, y, width, height, STEEL)
    pyxel.rect(x + 3, y + 3, width - 6, 5, BRASS if hot else NIGHT)
    if not hot:
        return
    for puff in range(3):
        rise = (clock + puff * 11) % 30
        pyxel.circ(x + 8 + puff * 12, y - rise, 2 + rise // 12, WHITE if puff % 2 else FOAM)


def shop(hot: bool, door_open: bool, clock: int) -> None:
    pyxel.cls(WHITE)
    for x in range(0, pyxel.width, TILE):
        pyxel.line(x, 20, x, COUNTER_TOP, FOAM)
    for y in range(20, COUNTER_TOP, TILE):
        pyxel.line(0, y, pyxel.width, y, FOAM)
    x, y, width, height = BOARD
    pyxel.rect(x, y, width, height, BARK)
    centered(x + width // 2, y + 6, "FISH. CHIPS.", BRASS, 1)
    centered(x + width // 2, y + 17, "FRIDAY: MUSIC", WHITE, 1)
    x, y, width, height = WINDOW
    pyxel.rect(x - 3, y - 3, width + 6, height + 6, WOOD)
    pyxel.rect(x, y, width, height, SEA)
    for row in range(y + 8, y + height, 8):
        pyxel.line(x + (clock // 4 + row) % 12, row, x + (clock // 4 + row) % 12 + 8, row, FOAM)
    x, y, width, height = DOOR
    pyxel.rect(x - 3, y - 3, width + 6, height + 3, BARK)
    pyxel.rect(x, y, width, height, NIGHT if door_open else WOOD)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, BARK)
    for x in range(0, pyxel.width, 16):
        pyxel.rect(x + (x // 16 % 2) * 8, FLOOR, 8, pyxel.height - FLOOR, WOOD)
    pyxel.rect(0, 0, pyxel.width, 20, NIGHT)


def counter(hot: bool, clock: int) -> None:
    pyxel.rect(0, COUNTER_TOP, 184, FLOOR - COUNTER_TOP, WOOD)
    pyxel.line(0, COUNTER_TOP, 183, COUNTER_TOP, BRASS)
    fryer(hot, clock)


def ma(name: str, flip: bool) -> None:
    blit(name, *MA_SPOT, flip, HERO)


def playing(hot: bool, clock: int, since: int) -> None:
    ma("Ma plays", False)
    counter(hot, clock)
    accordion(MA_SPOT[0], COUNTER_TOP - 6, 6 + round(pyxel.sin(clock * SQUEEZE_SPEED) * 6))
    notes(MA_SPOT[0] + 10, MA_SPOT[1] - 44, since, 20)


def dim() -> None:
    pyxel.dither(0.55)
    pyxel.rect(0, 0, pyxel.width, 200, NIGHT)
    pyxel.dither(1.0)
