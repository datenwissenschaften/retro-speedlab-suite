import pyxel

from retrospeedlab.games.caromfist.cast import HERO, PROP, WALK, accordion, act, blit, cone
from retrospeedlab.games.caromfist.draw import centered
from retrospeedlab.games.caromfist.palette import BARK, RUST, WHITE, WOOD
from retrospeedlab.games.caromfist.shop import COUNTER_TOP, DOOR, FLOOR, MA_SPOT, counter, dim, ma, playing, shop
from retrospeedlab.games.shared.cutscene import Move, Shot

PICKS_UP = 40
DOOR_IN = (DOOR[0] + DOOR[2] // 2, FLOOR)
KID_SPOT = (140, FLOOR)
KID_IN = Move(("Tamsin walk", "Tamsin"), 6, DOOR_IN, KID_SPOT, 0, 50, 0, True, PROP)
HANDS, TAKES, HOPS = 64, 96, 110
CASE = (120, COUNTER_TOP - 14, 34, 14)
PACKS, SHUTS = 40, 90
SWEEP_LEFT, SWEEP_RIGHT = 40, 150
FLIPS = 100
SIGN = (DOOR[0] + 6, DOOR[1] + 20, 24, 10)
BANGS, SHAKE = 12, 8
CRATE_WALK = Move(WALK, 6, DOOR_IN, (150, FLOOR), BANGS, 90, 0, True, HERO)
CHIPS_FROM = 50
TAMSIN_SEAT = (150, FLOOR)


def friday(clock: int) -> None:
    shop(True, False, clock)
    if clock < PICKS_UP:
        ma("Ma Fry", False)
        counter(True, clock)
        accordion(MA_SPOT[0] + 22, COUNTER_TOP - 8, 2)
        return
    playing(True, clock, clock - PICKS_UP)


def flashback(clock: int) -> None:
    shop(True, False, clock)
    ma("Ma Fry", False)
    counter(True, clock)
    act(KID_IN, clock)
    if clock < KID_IN.finish:
        return
    hop = 3 if clock >= HOPS and clock // 6 % 2 else 0
    blit("Tamsin", KID_SPOT[0], KID_SPOT[1] - hop, True, PROP)
    span = max(0, min(TAKES - HANDS, clock - HANDS))
    start = (MA_SPOT[0] + 16, COUNTER_TOP - 6)
    held = (KID_SPOT[0] - 6, KID_SPOT[1] - 16 - hop)
    x = start[0] + (held[0] - start[0]) * span // (TAKES - HANDS)
    y = start[1] + (held[1] - start[1]) * span // (TAKES - HANDS)
    cone(x, y)
    pyxel.dither(0.25)
    pyxel.rect(0, 0, pyxel.width, 200, WOOD)
    pyxel.dither(1.0)


def closing(clock: int) -> None:
    shop(False, False, clock)
    ma("Ma Fry", False)
    counter(False, clock)
    x, y, width, height = CASE
    pyxel.rect(x, y, width, height, BARK)
    if clock < PACKS:
        accordion(x + width // 2, y - 10, 4)
    lid = max(0, min(height, (SHUTS - clock) * height // (SHUTS - PACKS)))
    pyxel.rect(x, y - lid, width, 3, RUST)
    dim()


def sign(text: str) -> None:
    x, y, width, height = SIGN
    pyxel.rect(x, y, width, height, WHITE)
    centered(x + width // 2, y + 2, text, RUST, 1)


def sweeping(clock: int) -> None:
    shop(False, False, clock)
    counter(False, clock)
    sign("CLOSED" if clock >= FLIPS else "OPEN")
    x = SWEEP_LEFT + abs(clock % 120 - 60) * (SWEEP_RIGHT - SWEEP_LEFT) // 60
    blit("Ma Fry", x, FLOOR, clock % 120 < 60, HERO)
    pyxel.line(x + 10, FLOOR - 24, x + 18 + clock // 6 % 2 * 2, FLOOR - 1, WOOD)
    dim()


def bang(clock: int) -> None:
    shaking = BANGS <= clock < BANGS + SHAKE
    pyxel.camera(clock % 2 * 2 if shaking else 0, 0)
    shop(False, clock >= BANGS, clock)
    counter(False, clock)
    blit("Ma Fry", 70, FLOOR, clock < BANGS + 20, HERO)
    if clock >= BANGS:
        x, y = CRATE_WALK.place(clock)
        blit(CRATE_WALK.name(clock) if CRATE_WALK.shown(clock) else "Tamsin", x, y, True, HERO)
        blit("Crate", x, y - 44, False, HERO)
        blit("Fish", x - 4, y - 74, False, PROP)
    pyxel.camera()


def feast(clock: int) -> None:
    shop(True, False, clock)
    playing(True, clock, clock)
    blit("Tamsin", *TAMSIN_SEAT, True, HERO)
    if clock >= CHIPS_FROM:
        cone(TAMSIN_SEAT[0] - 12, TAMSIN_SEAT[1] - 26 - clock // 15 % 2)


FEAST = Shot(
    210,
    feast,
    (),
    ("THE FRYER SIZZLES. MA PLAYS.", "FIRST PORTION: TAMSIN'S, FREE."),
    "T240 Q100 @3 V40 O6 L64 [C D]6",
)
