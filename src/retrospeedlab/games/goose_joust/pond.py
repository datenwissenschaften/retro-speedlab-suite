import pyxel

from retrospeedlab.games.goose_joust.cast import CLOSE, WIDE, blit, hearts
from retrospeedlab.games.goose_joust.draw import band
from retrospeedlab.games.goose_joust.palette import (
    BARK,
    CLEAR_KEY,
    GOLD,
    LEAF,
    MIST,
    MOSS,
    RED,
    ROSE,
    SKY,
    WATER,
    WHITE,
    WOOD,
)
from retrospeedlab.games.goose_joust.pondview import hills, mill, wheel
from retrospeedlab.games.goose_joust.props import cloud, water
from retrospeedlab.games.goose_joust.sheet import FONT, spot
from retrospeedlab.games.goose_joust.tub import bob
from retrospeedlab.games.shared.font import text_width, write

WATER_Y = 150
LIFT = 48
KEEP_X, KEEP_BASE = 112, 98
MILL_SHIFT = 36
SIGN = "NO GEESE"
BANK_RIGHT = 128
QUEEN_SPOT = (40, WATER_Y - 4)
SIGN_X = 100
STRIKE, BOUNCED = 80, 130
TOPPLES, SPLASHES, PADDLES = 20, 60, 90
DRIFT_IN, FLOATS, HANDED = 150, 40, 160


def pond(sky: int, clock: int) -> None:
    pyxel.cls(sky)
    band(0, 60, SKY if sky == SKY else ROSE, 4)
    for origin, y, size in ((20, 50, 6), (150, 34, 8)):
        cloud((origin + clock // 6) % 300 - 30, y, size, WHITE)
    pyxel.camera(0, LIFT)
    hills()
    pyxel.camera(-MILL_SHIFT, LIFT)
    mill()
    wheel(clock * 3)
    pyxel.camera()
    water(WATER_Y, clock, WATER, SKY)
    pyxel.rect(0, WATER_Y + 60, pyxel.width, pyxel.height - WATER_Y - 60, WATER)


def swim(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    pyxel.clip(0, 0, pyxel.width, WATER_Y + 2)
    blit(name, x, y, flip, scale)
    pyxel.clip()


def spin(name: str, x: int, y: int, angle: int, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    pyxel.blt(
        x - width // 2,
        y - height // 2,
        placement.bank,
        placement.x,
        placement.y,
        width,
        height,
        CLEAR_KEY,
        angle,
        scale,
    )


def splash(x: int, since: int) -> None:
    if not 0 <= since < 40:
        return
    for ring in range(3):
        reach = since + ring * 6
        pyxel.ellib(x - reach, WATER_Y - 2, reach * 2, 6, WHITE if ring % 2 else MIST)
    for drop in range(6):
        pyxel.pset(x + (drop - 3) * since // 2, WATER_Y - 20 - since + since * since // 16, WHITE)


def no_geese_bank(clock: int) -> None:
    pyxel.rect(0, WATER_Y - 6, BANK_RIGHT, 14, BARK)
    pyxel.rect(0, WATER_Y - 6, BANK_RIGHT, 3, LEAF)
    pyxel.line(0, WATER_Y - 3, BANK_RIGHT - 1, WATER_Y - 3, MOSS)
    width = text_width(SIGN, 1) + 8
    pyxel.rect(SIGN_X - 1, WATER_Y - 34, 3, 28, BARK)
    pyxel.rect(SIGN_X - width // 2, WATER_Y - 46, width, 13, WOOD)
    pyxel.rectb(SIGN_X - width // 2, WATER_Y - 46, width, 13, BARK)
    write(FONT, SIGN_X - width // 2 + 4, WATER_Y - 43, SIGN, RED, 1)
    nod = clock // 30 % 2
    blit("Queen up" if nod else "Queen down", QUEEN_SPOT[0], QUEEN_SPOT[1] + nod, False, WIDE)


def riders(clock: int, bases: tuple[int, ...]) -> None:
    for index, base in enumerate(bases):
        turn = clock * 2 + index * 90
        x = base + round(pyxel.sin(turn) * 14)
        flap = (clock + index * 10) // 6 % 2
        swim("Drake up" if flap else "Drake down", x, WATER_Y + 6 + bob(clock, index), pyxel.cos(turn) < 0, WIDE)


def swan_keep(x: int, base: int, clock: int) -> None:
    pyxel.rect(x - 16, base - 26, 32, 26, MIST)
    for tower in (x - 22, x + 14):
        pyxel.rect(tower, base - 38, 8, 38, MIST)
        pyxel.tri(tower - 1, base - 38, tower + 8, base - 38, tower + 3, base - 46, RED)
    for crenel in range(x - 16, x + 16, 6):
        pyxel.rect(crenel, base - 30, 3, 4, MIST)
    pyxel.rect(x - 4, base - 12, 8, 12, BARK)
    pyxel.line(x, base - 26, x, base - 40, BARK)
    wave = clock // 8 % 2
    pyxel.rect(x + 1, base - 40 + wave, 7, 4, WHITE)


def guarded(clock: int) -> None:
    pond(SKY, clock)
    swan_keep(KEEP_X, KEEP_BASE, clock)
    riders(clock, (56, 112, 168))


def millpond(clock: int) -> None:
    pond(SKY, clock)
    riders(clock, (150, 200))
    no_geese_bank(clock)


def joust(clock: int) -> None:
    pond(SKY, clock)
    flight = min(clock, STRIKE)
    x = 40 + flight * 130 // STRIKE
    y = WATER_Y + 4 - 20 * flight // STRIKE - 320 * flight * (STRIKE - flight) // STRIKE**2
    if clock < STRIKE:
        swim("Drake down", 170, WATER_Y + 6 + bob(clock, 1), True, WIDE)
        blit("Mabel flap" if clock // 4 % 2 else "Mabel", x, y, False, WIDE)
        return
    fall = clock - STRIKE
    if fall < 40:
        spin("Drake up", 170 + fall, WATER_Y - 20 + fall * fall // 30, fall * 12, WIDE)
    splash(186, fall - 30)
    back = min(fall, BOUNCED - STRIKE)
    glide_x = 170 - back * 100 // (BOUNCED - STRIKE)
    span = BOUNCED - STRIKE
    glide_y = WATER_Y - 16 + 20 * back // span - 160 * back * (span - back) // span**2
    if clock < BOUNCED:
        blit("Mabel flap" if clock // 4 % 2 else "Mabel", glide_x, glide_y, True, WIDE)
    else:
        swim("Mabel", glide_x, WATER_Y + 4 + bob(clock, 2), True, WIDE)
    if fall < 16 and fall // 2 % 2:
        for dx, dy in ((-14, -30), (12, -34), (0, -42)):
            pyxel.circb(170 + dx, WATER_Y - 20 + dy, 2, GOLD)


def unseated(clock: int) -> None:
    pond(SKY, clock)
    if clock < SPLASHES:
        tilt = max(0, clock - TOPPLES) * 4
        drop = max(0, clock - TOPPLES) ** 2 // 40
        pyxel.clip(0, 0, pyxel.width, WATER_Y + 4)
        spin("Queen up", 140, WATER_Y - 14 + drop, tilt, WIDE)
        pyxel.clip()
    splash(146, clock - SPLASHES)
    if clock >= PADDLES:
        x = 120 + (clock - PADDLES) * 2
        swim("Queen down", x, WATER_Y + 8, False, WIDE)
        if clock // 20 % 2:
            pyxel.circ(x + 10, WATER_Y - 54 - clock % 20, 3, MIST)
        for index in range(2):
            swim("Cygnet down", x - 50 - index * 28, WATER_Y + 6 + bob(clock, index), False, WIDE)
    hover = round(pyxel.sin(clock * 6) * 4)
    honking = clock >= PADDLES and clock // 10 % 3 == 0
    blit("Mabel honk" if honking else "Mabel flap" if clock // 5 % 2 else "Mabel", 60, 110 + hover, False, WIDE)


def floats(clock: int) -> None:
    pond(ROSE, clock)
    for index, phase in enumerate((0, 120)):
        turn = (clock * 2 + phase) % 360
        x, y = 60 + round(pyxel.cos(turn) * 14), WATER_Y + 3 + round(pyxel.sin(turn) * 2)
        swim("Gosling", x + index * 34, y, pyxel.sin(turn) > 0, WIDE)
    reach = min(clock, DRIFT_IN)
    wonk_x = 20 + reach * 80 // DRIFT_IN
    sink = max(0, FLOATS - clock) // 6
    for ripple in range(3):
        pyxel.line(
            wonk_x - 20 - ripple * 8, WATER_Y + 2 + ripple, wonk_x - 14 - ripple * 8, WATER_Y + 2 + ripple, WHITE
        )
    swim("Gosling", wonk_x, WATER_Y + 8 + sink + bob(clock, 5), False, CLOSE)
    pad_x = wonk_x + 30 if clock < HANDED else 118
    swim("Lily pad", pad_x, WATER_Y + 4, False, WIDE)
    swim("Mabel honk" if HANDED <= clock < HANDED + 20 else "Mabel", 146, WATER_Y + 10, True, CLOSE)
    hearts(132, 100, clock - HANDED)
