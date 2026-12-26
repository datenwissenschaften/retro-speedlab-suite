import pyxel

from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.lab import FLOOR_Y
from retrospeedlab.games.zenith_rush.cast import HERO, blit
from retrospeedlab.games.zenith_rush.palette import (
    BLUE,
    CRIMSON,
    CYAN,
    DUSK,
    GREEN,
    NAVY,
    ORANGE,
    ORCHID,
    PEACH,
    SILVER,
    STEEL,
    TEAL,
    VIOLET,
    VOID,
    WHITE,
    YELLOW,
)
from retrospeedlab.games.zenith_rush.sheet import FONT, spot

SHIP_SPOT, CRADLE_TOP = (114, 128), 150
PHOTO_LEFT, PHOTO_TOP, PHOTO_WIDTH, PHOTO_HEIGHT, PHOTO_SETTLES = 64, 18, 128, 168, 24
PICTURE_INSET, PICTURE_HEIGHT = 8, 132
SEPIA = {
    **dict.fromkeys((WHITE, SILVER, CYAN, YELLOW, PEACH), PEACH),
    **dict.fromkeys((BLUE, STEEL, ORANGE, GREEN, ORCHID, TEAL), ORANGE),
    **dict.fromkeys((NAVY, DUSK, VIOLET, CRIMSON), DUSK),
}
DASH_TOP = 156
GAUGES = (40, 76, 180, 216)


def ship(x: int, y: int, scale: float) -> None:
    piece = spot("Swiftlet")
    pyxel.blt(x - 8, y - 8, piece.bank, piece.x, piece.y, 16, 16, VOID, scale=scale)


def cradle() -> None:
    for leg in (-18, 14):
        pyxel.rect(SHIP_SPOT[0] + leg, CRADLE_TOP, 4, FLOOR_Y - CRADLE_TOP, STEEL)
    pyxel.rect(SHIP_SPOT[0] - 22, CRADLE_TOP, 44, 4, SILVER)


def sepia() -> None:
    for source, target in SEPIA.items():
        pyxel.pal(source, target)


def photo(clock: int) -> None:
    pyxel.cls(DUSK)
    for y in range(4, pyxel.height, 12):
        pyxel.line(0, y, pyxel.width, y + y % 5 - 2, VIOLET)
    lift = max(0, PHOTO_SETTLES - clock)
    top = PHOTO_TOP + lift * lift // 3
    pyxel.dither(0.5)
    pyxel.rect(PHOTO_LEFT + 5, top + 5, PHOTO_WIDTH, PHOTO_HEIGHT, VOID)
    pyxel.dither(1.0)
    pyxel.rect(PHOTO_LEFT, top, PHOTO_WIDTH, PHOTO_HEIGHT, WHITE)
    left, inner_top = PHOTO_LEFT + PICTURE_INSET, top + PICTURE_INSET
    width = PHOTO_WIDTH - 2 * PICTURE_INSET
    pyxel.rect(left, inner_top, width, PICTURE_HEIGHT, PEACH)
    pyxel.dither(0.5)
    pyxel.rect(left, inner_top + PICTURE_HEIGHT // 2, width, PICTURE_HEIGHT // 2, ORANGE)
    pyxel.dither(1.0)
    sepia()
    ship(128, inner_top + 74, 5)
    head = spot("Ada young")
    pyxel.blt(128 - 8, inner_top + 46, head.bank, head.x, head.y, 16, 8, VOID, scale=3)
    pyxel.pal()
    pyxel.rectb(left, inner_top, width, PICTURE_HEIGHT, DUSK)
    write_centered(FONT, top + PICTURE_INSET + PICTURE_HEIGHT + 9, "ADA. FIRST FLIGHT.", (DUSK, PEACH), 1)
    sweep = clock * 3 % 240 - 40
    for offset in range(3):
        x = left + sweep + offset * 4
        if left <= x < left + width - 12:
            pyxel.line(x, inner_top + 2, x + 10, inner_top + 12, WHITE)


def gauge(x: int, clock: int) -> None:
    pyxel.circ(x, DASH_TOP + 18, 11, SILVER)
    pyxel.circ(x, DASH_TOP + 18, 9, NAVY)
    angle = 200 + pyxel.sin(clock * 5 + x * 3) * 40
    pyxel.line(x, DASH_TOP + 18, x + pyxel.cos(angle) * 7, DASH_TOP + 18 + pyxel.sin(angle) * 7, YELLOW)


def dashboard(clock: int) -> None:
    pyxel.tri(0, 10, 30, 10, 0, DASH_TOP, STEEL)
    pyxel.tri(256, 10, 226, 10, 256, DASH_TOP, STEEL)
    pyxel.rect(0, 0, pyxel.width, 10, STEEL)
    pyxel.line(0, 10, pyxel.width, 10, SILVER)
    pyxel.line(30, 10, 0, DASH_TOP, SILVER)
    pyxel.line(226, 10, 255, DASH_TOP, SILVER)
    pyxel.rect(0, DASH_TOP, pyxel.width, 200 - DASH_TOP, DUSK)
    pyxel.line(0, DASH_TOP, pyxel.width, DASH_TOP, SILVER)
    for x in GAUGES:
        gauge(x, clock)
    pyxel.rect(108, DASH_TOP + 4, 40, 36, NAVY)
    blit("Radio on" if clock // 10 % 2 else "Radio", 128, DASH_TOP + 36, False, HERO)
    pyxel.rect(0, 200, pyxel.width, 40, VOID)
    if clock // 30 % 2:
        pyxel.pset(150, DASH_TOP + 30, CRIMSON)
