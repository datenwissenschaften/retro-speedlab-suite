import pyxel

from retrospeedlab.games.scarabogey.cast import CLOSE, HERO, WALK, act, blit, carried
from retrospeedlab.games.scarabogey.cheer import hearts, notes
from retrospeedlab.games.scarabogey.furniture import SEAT_Y, dresser, glass_door, shelf, stool
from retrospeedlab.games.scarabogey.greenhouse import BENCH_Y, ROOM_FLOOR, benches, sky_glass
from retrospeedlab.games.scarabogey.keepsake import held_photo
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, NIGHT, SAND, SKY
from retrospeedlab.games.scarabogey.vow import FULL_DUST
from retrospeedlab.games.shared.cutscene import Move

DUSK = (NIGHT, NIGHT, SKY, SAND, GOLD)
SUN_X, SUNSET_DONE = 44, 24
STOOL_X = 70
GRAN_SEAT = (STOOL_X, SEAT_Y + 2)
LOOKS, OPENS, GLAD, STOOD = 40, 34, 116, 132
DOORWAY, INSIDE = (252, ROOM_FLOOR), (186, ROOM_FLOOR)
KAZOO_AT = (-28, -14)
LOADED = (("Trophy", (10, -36), HERO), ("Kazoo", KAZOO_AT, HERO))
WALK_IN = Move(WALK, 8, DOORWAY, INSIDE, OPENS + 6, 110, 0, True, CLOSE)
VISIT = carried((WALK_IN, Move(("Kessa",), 8, INSIDE, INSIDE, 110, 221, 0, True, CLOSE)), LOADED)
GRAN_STANDS = Move(("Gran glad",), 4, GRAN_SEAT, (118, ROOM_FLOOR), GLAD, STOOD, 16, False, CLOSE)


def parlour(clock: int, sunk: int) -> None:
    sky_glass(DUSK, clock)
    pyxel.circ(SUN_X, BENCH_Y - 30 + sunk, 12, CREAM)
    pyxel.rect(0, BENCH_Y - 12, pyxel.width, 12, NIGHT)
    for x in range(0, pyxel.width, 14):
        pyxel.circ(x, BENCH_Y - 12 - x * 5 % 4, 6, NIGHT)
    benches(clock)
    shelf()
    dresser(0, FULL_DUST)
    stool(STOOL_X)


def waiting(clock: int) -> None:
    parlour(clock, clock // 10)
    sigh = 1 if clock // 50 % 3 == 2 else 0
    blit("Gran sad", GRAN_SEAT[0], GRAN_SEAT[1] + sigh, False, CLOSE)
    held_photo(GRAN_SEAT[0] + 16, SEAT_Y - 22 + sigh)
    drift = clock // 3
    pyxel.pset(30 + drift % 160, 70 + round(pyxel.sin(clock * 5) * 8), GOLD if clock // 8 % 2 else SAND)


def kazoo(clock: int) -> None:
    parlour(clock, SUNSET_DONE)
    glass_door(clock >= OPENS, SAND)
    if clock < GLAD:
        blit("Gran" if clock >= LOOKS else "Gran sad", *GRAN_SEAT, False, CLOSE)
        held_photo(GRAN_SEAT[0] + 16, SEAT_Y - 22)
    for move in VISIT:
        act(move, clock)
    x, y = WALK_IN.place(clock)
    notes(x + KAZOO_AT[0] - 10, y + KAZOO_AT[1] - 12, clock - 14, 16, (CREAM, GOLD))
    act(GRAN_STANDS, clock)
    if clock >= STOOD:
        blit("Gran glad", 118, ROOM_FLOOR, False, CLOSE)
        hearts(120, ROOM_FLOOR - 52, clock - STOOD, 3)
