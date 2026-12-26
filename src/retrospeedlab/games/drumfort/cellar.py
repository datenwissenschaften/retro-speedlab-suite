import pyxel

from retrospeedlab.games.drumfort.palette import (
    BLUE,
    BRONZE,
    CREAM,
    GOLD,
    INK,
    ORANGE,
    STEEL,
)
from retrospeedlab.games.drumfort.stagehand import HERO, LAB_INK, PROP, blit, cast, stand, walk
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_Y,
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    RISER_X,
    VALVE_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    draw_lab_front,
    draw_lab_room,
)

ROOM = 4
OILED, YAWNS, DRIP_EVERY = 40, 140, 14
CAP_OFF, EXITS = 100, 150
OILING = (
    walk(("Pim nightcap", "Pim oiling"), (DOOR_X + 16, FLOOR_Y), (218, FLOOR_Y), (0, OILED)),
    stand(("Pim nightcap", "Pim oiling"), (218, FLOOR_Y), (OILED, YAWNS), HERO),
    stand(("Pim yawn",), (218, FLOOR_Y), (YAWNS, 255), HERO),
)
BEDTIME = (
    stand(("Pim nightcap", "Pim yawn"), (118, FLOOR_Y), (0, 60), HERO),
    Move(("Pim nightcap",), 8, (118, FLOOR_Y), (118, FLOOR_Y), 60, CAP_OFF, 0, True, HERO),
    Move(("Nightcap",), 8, (114, 136), (28, 144), CAP_OFF, CAP_OFF + 24, 30, False, HERO),
    Move(("Pim 1",), 8, (118, FLOOR_Y), (118, FLOOR_Y), CAP_OFF, EXITS, 0, False, HERO),
    walk(("Pim 1", "Pim 2"), (118, FLOOR_Y), (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (EXITS, 182)),
)
LIGHT_ON, INDOORS = 109, 84
HOME = (
    Move(
        ("Pim 1", "Pim 2"), 6, (-8, QUAY_Y), (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y), 0, INDOORS, 0, False, PROP
    ),
)


def cot() -> None:
    pyxel.rect(14, 144, 4, FLOOR_Y - 144, BRONZE)
    pyxel.rect(98, 150, 4, FLOOR_Y - 150, BRONZE)
    pyxel.rect(16, 150, 84, 8, CREAM)
    pyxel.rect(18, 142, 18, 9, CREAM)
    pyxel.line(19, 150, 34, 150, STEEL)
    pyxel.rect(38, 146, 62, 12, BLUE)
    pyxel.line(38, 146, 99, 146, CREAM)
    pyxel.rect(16, 158, 84, 3, BRONZE)


def cellar(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    cot()
    cast(OILING, clock)
    if OILED <= clock < YAWNS:
        fall = (clock - OILED) % DRIP_EVERY * 2
        pyxel.rect(RISER_X - 4, VALVE_Y + 3 + fall, 2, 2, GOLD)
    if YAWNS - 20 <= clock < YAWNS:
        blit(f"Tink {clock // 5 % 2 + 1}", RISER_X - 3, VALVE_Y + 4, False, PROP)


def bedtime(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.dither(0.25 + clock // 6 % 3 * 0.12)
    pyxel.rect(WINDOW_X, WINDOW_Y + WINDOW_HEIGHT // 2, WINDOW_WIDTH, WINDOW_HEIGHT // 2, ORANGE)
    pyxel.dither(1.0)
    if clock >= EXITS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    cot()
    if clock >= CAP_OFF + 24:
        blit("Nightcap", 28, 144, False, HERO)
    cast(BEDTIME, clock)


def homecoming(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if INDOORS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    cast(HOME, clock)
