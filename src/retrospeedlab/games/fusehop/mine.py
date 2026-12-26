import pyxel

from retrospeedlab.games.fusehop.cast import WIDE, act, blit
from retrospeedlab.games.fusehop.draw import cavern
from retrospeedlab.games.fusehop.palette import CLAY, CREAM, DEEP, INK, OCHRE, ROCKY, RUST, SHADOW, SKY, STONE
from retrospeedlab.games.shared.cutscene import Move

GROUND_Y = 160
PIT_LEFT, PIT_RIGHT = 112, 168
JAR_X = 104
LIT, BOOM, LANDED = 24, 64, 104
BORER_X, BORER_TOP, BORER_WIDTH, BORER_HEIGHT = 128, 104, 96, 52
DRILL_LENGTH = 52
ARRIVES = 60
BREAKS = 40
SHARDS = ((-3, -5, RUST), (2, -6, CLAY), (4, -3, SHADOW), (-5, -2, STONE), (1, -7, RUST), (-2, -4, OCHRE))


def ground(clock: int) -> None:
    cavern()
    for left, right in ((0, PIT_LEFT), (PIT_RIGHT, pyxel.width)):
        pyxel.rect(left, GROUND_Y, right - left, pyxel.height - GROUND_Y, ROCKY)
        pyxel.line(left, GROUND_Y, right - 1, GROUND_Y, STONE)
        for x in range(left + 4, right - 4, 14):
            pyxel.rect(x, GROUND_Y + 8 + x % 7, 6, 3, SHADOW)
    pyxel.rect(PIT_LEFT, GROUND_Y, PIT_RIGHT - PIT_LEFT, pyxel.height - GROUND_Y, INK)


def boom(x: int, y: int, since: int) -> None:
    if not 0 <= since < 24:
        return
    pyxel.circ(x, y, 6 + since, OCHRE if since < 12 else CLAY)
    pyxel.circ(x, y, 3 + since // 2, CREAM)
    for ray in range(8):
        reach = 10 + since * 2
        pyxel.pset(x + round(pyxel.cos(ray * 45) * reach), y + round(pyxel.sin(ray * 45) * reach), CREAM)


BLAST_MOVES = (
    Move(("Ottie stand", "Ottie walk"), 6, (20, GROUND_Y), (84, GROUND_Y), 0, LIT, 0, False, WIDE),
    Move(("Ottie stand",), 4, (84, GROUND_Y), (84, GROUND_Y), LIT, BOOM, 0, False, WIDE),
    Move(("Ottie blasted",), 4, (84, GROUND_Y), (200, GROUND_Y), BOOM, LANDED, 70, False, WIDE),
    Move(("Ottie cheer",), 4, (200, GROUND_Y), (200, GROUND_Y), LANDED, 256, 0, False, WIDE),
)


def blast(clock: int) -> None:
    if BOOM <= clock < BOOM + 8:
        pyxel.camera(clock % 2 * 4 - 2, clock // 2 % 2 * 2)
    ground(clock)
    if LIT <= clock < BOOM:
        blit("Jar", JAR_X, GROUND_Y, False, WIDE)
        if clock // 2 % 2:
            pyxel.circ(JAR_X + 2, GROUND_Y - 30, 2, OCHRE)
            pyxel.pset(JAR_X + 4, GROUND_Y - 33, CREAM)
    for each in BLAST_MOVES:
        act(each, clock)
    boom(JAR_X, GROUND_Y - 12, clock - BOOM)
    pyxel.camera()


def drill(base: int, middle: int, spin: int) -> None:
    tip_x = base - DRILL_LENGTH
    pyxel.tri(base, middle - 18, base, middle + 18, tip_x, middle, OCHRE)
    for along in range(spin % 8, base - tip_x, 8):
        reach = 18 * (base - tip_x - along) // (base - tip_x)
        x = tip_x + along
        pyxel.line(x, middle - reach, x + 4, middle + reach // 2, CREAM)


def borer(left: int, clock: int, eye: int) -> None:
    top, middle = BORER_TOP, BORER_TOP + BORER_HEIGHT // 2
    pyxel.rect(left, top, BORER_WIDTH, BORER_HEIGHT, RUST)
    pyxel.rectb(left, top, BORER_WIDTH, BORER_HEIGHT, CLAY)
    pyxel.rect(left + 4, top + BORER_HEIGHT - 12, BORER_WIDTH - 8, 14, SHADOW)
    for tread in range(-(clock % 8), BORER_WIDTH - 8, 8):
        pyxel.circ(left + 8 + tread, top + BORER_HEIGHT - 4, 3, STONE)
    pyxel.circ(left + 34, top + 16, 7, INK)
    pyxel.circ(left + 34, top + 16, 5, eye)
    for rivet in range(left + 6, left + BORER_WIDTH - 4, 10):
        pyxel.pset(rivet, top + 4, CLAY)
    pyxel.rect(left + 60, top - 14, 10, 14, SHADOW)
    for puff in range(3):
        rise = (clock + puff * 9) % 27
        pyxel.circ(left + 65 - puff * 3, top - 18 - rise, 2 + rise // 9, STONE)
    drill(left - 2, middle, clock * 3)


def rubble(clock: int) -> None:
    for rock in range(8):
        fall = (clock * 3 + rock * 31) % 120
        pyxel.rect(20 + rock * 29 % 200, fall, 3, 3, STONE if rock % 2 else ROCKY)


def tunnel(clock: int) -> None:
    pyxel.cls(INK)
    if clock // 30 % 2 and clock > ARRIVES:
        pyxel.camera(clock % 2 * 2 - 1, 0)
    pyxel.rect(0, GROUND_Y, pyxel.width, pyxel.height - GROUND_Y, DEEP)
    pyxel.line(0, GROUND_Y, pyxel.width, GROUND_Y, SHADOW)
    left = BORER_X + max(0, ARRIVES - clock) * 2
    borer(left, clock, SKY if clock // 12 % 3 else CREAM)
    rubble(clock)
    pyxel.camera()


def scrap(clock: int) -> None:
    ground(clock)
    pyxel.rect(PIT_LEFT, GROUND_Y, PIT_RIGHT - PIT_LEFT, 4, ROCKY)
    if clock < BREAKS:
        if clock // 3 % 2:
            pyxel.camera(clock % 2 * 2 - 1, 0)
        borer(BORER_X, clock, CREAM if clock // 4 % 2 else RUST)
        pyxel.camera()
    else:
        since = clock - BREAKS
        for index, (vx, vy, color) in enumerate(SHARDS):
            x = BORER_X + 20 + index * 12 + vx * since
            y = BORER_TOP + 20 + vy * since + since * since // 6
            if y < pyxel.height:
                pyxel.rect(x, y, 10 + index % 3 * 4, 8, color)
        for puff in range(5):
            rise = min(since, 60) // 2
            pyxel.circ(BORER_X + 10 + puff * 18, GROUND_Y - 10 - rise - puff % 2 * 6, 6 + since // 10, STONE)
    boom(BORER_X + 48, BORER_TOP + 26, clock - BREAKS)
    cheering = clock >= BREAKS + 10
    hop = abs(round(pyxel.sin(clock * 9) * 10)) if cheering else 0
    blit("Ottie cheer" if cheering else "Ottie stand", 52, GROUND_Y - hop, False, WIDE)
