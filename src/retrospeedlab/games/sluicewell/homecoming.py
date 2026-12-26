import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front
from retrospeedlab.games.sluicewell.canal import LAB_INK, bank, lock_house, water
from retrospeedlab.games.sluicewell.cast import FIGURE, PROP, act, blit
from retrospeedlab.games.sluicewell.narrowboat import ROOF, STERN, bob, deck_spot, narrowboat
from retrospeedlab.games.sluicewell.palette import INK, NIGHT, RIVER, RUST, SAND

ROOM = 10
BOAT_FROM, BOAT_TO, GLIDE, THROWS, CAUGHT = -120, 120, 210, 112, 146
FAR_BANK, NEAR_WATER, WREN_SPOT = 128, 164, (214, 128)
DAWN = (NIGHT, RIVER, RUST, SAND)
LIGHT_ON, FRONT_DOOR_OPENS = 110, 86


def boat_left(clock: int) -> int:
    return BOAT_FROM + (BOAT_TO - BOAT_FROM) * min(clock, GLIDE) // GLIDE


THROWN_FROM = deck_spot(boat_left(THROWS), NEAR_WATER, STERN)
TOSS = Move(
    ("Tin",),
    4,
    (THROWN_FROM[0] + 8, THROWN_FROM[1] - 30),
    (WREN_SPOT[0], WREN_SPOT[1] - 30),
    THROWS,
    CAUGHT,
    46,
    False,
    PROP,
)


def through(clock: int) -> None:
    pyxel.cls(DAWN[0])
    for band, color in enumerate(DAWN[1:], start=1):
        pyxel.dither(0.5)
        pyxel.rect(0, 36 + band * 22, pyxel.width, 4, color)
        pyxel.dither(1.0)
        pyxel.rect(0, 40 + band * 22, pyxel.width, FAR_BANK, color)
    pyxel.circ(60, FAR_BANK, 12, SAND)
    bank(FAR_BANK, 0, pyxel.width)
    lock_house(150, FAR_BANK, True, clock)
    caught = clock >= CAUGHT
    blit("Keeper cheer" if caught else "Keeper", *WREN_SPOT, False, FIGURE)
    if caught:
        blit("Tin", WREN_SPOT[0], WREN_SPOT[1] - 30, False, PROP)
    waterline = NEAR_WATER + bob(clock)
    left = boat_left(clock)
    narrowboat(left, waterline, True, clock)
    stern = deck_spot(left, waterline, STERN)
    blit("Dot wave" if THROWS <= clock < THROWS + 20 else "Dot", *stern, False, FIGURE)
    blit("Biscuit wag" if clock // 8 % 2 else "Biscuit", *deck_spot(left, waterline, ROOF), False, FIGURE)
    act(TOSS, clock)
    water(waterline + 2, clock, 2)


def lab_front(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    blit("Barge", 206, QUAY_Y + 14 + bob(clock), True, PROP)
