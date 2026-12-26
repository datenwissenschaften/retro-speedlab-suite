import pyxel

from retrospeedlab.games.zenith_rush.backdrop import draw_backdrop
from retrospeedlab.games.zenith_rush.cast import ring
from retrospeedlab.games.zenith_rush.hangar import ship
from retrospeedlab.games.zenith_rush.palette import VOID, WHITE
from retrospeedlab.games.zenith_rush.sheet import spot
from retrospeedlab.games.zenith_rush.sprites import animation, blit, blit_white
from retrospeedlab.games.zenith_rush.themes import THEMES

CRUISE, FAST = 120, 260
ZENITH_SPOT, BOSS_SCALE = (128, 70), 2
SWIFTLET_Y, RING_RADIUS = 168, 20
VOLLEY, CATCH = 60, 40
PARADE = ((0, 44, 2), (150, 84, 3), (60, 124, 2), (220, 124, 2), (300, 44, 2))
PARADE_LAP = 380
PEASHOT_EVERY = 24
BREAKS, BOOMS = 90, 7
RISE_FROM, RISE_TO = 230, 64


def big_guns(clock: int) -> None:
    draw_backdrop(THEMES[2], clock * 2, CRUISE, clock)
    for start, y, speed in PARADE:
        x = (start + clock * speed) % PARADE_LAP - 60
        piece = spot(f"Hauler {animation(clock, 2)}")
        pyxel.blt(x - 16, y - 8, piece.bank, piece.x, piece.y, 32, 16, VOID, scale=2)
        if (clock + start) % 40 < 6:
            blit(f"Orb {animation(clock, 2)}", x + 36 + (clock + start) % 40 * 3, y)
    since = clock % PEASHOT_EVERY
    blit(f"Shot {animation(clock, 2)}", 128, SWIFTLET_Y - 18 - since * 3)
    if clock > 100 and clock % 50 < 12:
        ring(128, SWIFTLET_Y, RING_RADIUS + clock % 50 // 3, clock)
    ship(128, SWIFTLET_Y, 2)


def boss(clock: int, flash: bool, shake: int) -> None:
    piece = spot(f"Zenith {animation(clock, 2)}")
    x, y = ZENITH_SPOT[0] - 24 + shake, ZENITH_SPOT[1] - 16
    if flash:
        for colour in range(1, 16):
            pyxel.pal(colour, WHITE)
    pyxel.blt(x, y, piece.bank, piece.x, piece.y, 48, 32, VOID, scale=BOSS_SCALE)
    pyxel.pal()


def zenith(clock: int) -> None:
    draw_backdrop(THEMES[5], clock * 3, FAST, clock)
    beat = clock % VOLLEY
    hit = beat < 6 and clock > VOLLEY
    boss(clock, hit, beat % 2 * 2 if hit else 0)
    span = SWIFTLET_Y - ZENITH_SPOT[1] - 50
    for lane in (-30, 0, 30):
        if beat < CATCH:
            blit(
                f"Orb {animation(clock, 2)}",
                128 + lane * (CATCH - beat) // CATCH,
                ZENITH_SPOT[1] + 30 + span * beat // CATCH,
            )
        else:
            blit(f"Reflected {animation(clock, 2)}", 128 + lane // 2, SWIFTLET_Y - 24 - (beat - CATCH) * 5)
    if CATCH - 4 <= beat < CATCH + 8:
        ring(128, SWIFTLET_Y, RING_RADIUS + max(0, beat - CATCH) * 2, clock)
    ship(128, SWIFTLET_Y, 2)


def booms(clock: int, spread: int) -> None:
    for boom in range(BOOMS):
        age = (clock + boom * 9) % 27
        x = ZENITH_SPOT[0] + (boom * 37 + clock // 27 * 23) % spread - spread // 2
        y = ZENITH_SPOT[1] + (boom * 19 + clock // 27 * 11) % 40 - 20
        blit(f"Boom {age // 9 + 1}", x, y)


def halves(clock: int) -> None:
    piece = spot("Zenith 2")
    drift = clock - BREAKS
    for side in (0, 1):
        away = drift if side else -drift
        x, y = ZENITH_SPOT[0] - 36 + side * 48 + away, ZENITH_SPOT[1] - 16 + drift * drift // 20
        pyxel.blt(x, y, piece.bank, piece.x + side * 24, piece.y, 24, 32, VOID, rotate=away * 2, scale=BOSS_SCALE)


def fall(clock: int) -> None:
    draw_backdrop(THEMES[5], clock, CRUISE, clock)
    if clock < BREAKS:
        boss(clock, clock % 8 < 2, clock % 4 - 2)
        booms(clock, 90)
    else:
        halves(clock)
        if clock < BREAKS + 40:
            booms(clock, 120)
            if clock < BREAKS + 6:
                blit_white("Boom 3", *ZENITH_SPOT)
    y = RISE_FROM - (RISE_FROM - RISE_TO) * max(0, clock - 60) // 120
    blit(f"Wake {animation(clock * 2, 2)}", 128, y + 12)
    ship(128, y, 1)
