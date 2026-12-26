import pyxel

from retrospeedlab.games.keytooth.cast import FULL_SET, LAB_INK, PROP, ROOM, move, tumbler
from retrospeedlab.games.keytooth.flourish import notes, snow
from retrospeedlab.games.keytooth.homecoming import curled, jingling, reunion
from retrospeedlab.games.keytooth.keyring import jingle, key_ring
from retrospeedlab.games.keytooth.palette import BONE, GOLD, INK
from retrospeedlab.games.keytooth.standoff import STANDOFF_Y, WARDEN_SPOT
from retrospeedlab.games.keytooth.tuning import START_TEETH
from retrospeedlab.games.keytooth.vault import RING_ON_DOOR, safe, vault_room, warden
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

FADES, OPENS, FLIES, CAUGHT = 80, 30, 60, 100
HER_SPOT = (64, STANDOFF_Y)
RING_FROM, RING_TO = RING_ON_DOOR, (HER_SPOT[0], HER_SPOT[1] - 56)
RING_FLIGHT = Move(("Ring key",), 4, RING_FROM, RING_TO, FLIES, CAUGHT, 40, False, PROP)
CHEER: tuple[Move, ...] = (
    move("Tine down", HER_SPOT, HER_SPOT, (0, CAUGHT), 0, False),
    move("Tine bite", HER_SPOT, HER_SPOT, (CAUGHT, CAUGHT + 20), 18, False),
    move("Tine down", HER_SPOT, HER_SPOT, (CAUGHT + 20, CAUGHT + 30), 0, False),
    move("Tine bite", HER_SPOT, HER_SPOT, (CAUGHT + 30, CAUGHT + 50), 18, False),
    move("Tine down", HER_SPOT, HER_SPOT, (CAUGHT + 50, 255), 0, False),
)
LIGHT_ON, FRONT_DOOR_OPENS = 109, 84
HOME_MOVES = (Move(("Tine side",), 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 6, False, PROP),)


def beaten(clock: int) -> None:
    vault_room(clock)
    safe(max(0, clock - OPENS), clock)
    if clock < FADES:
        warden(WARDEN_SPOT[0], WARDEN_SPOT[1] + clock // 8, clock, clock + 1)
    at = tumbler(CHEER, clock, START_TEETH)
    if clock < FLIES:
        key_ring(RING_FLIGHT.start[0], RING_FLIGHT.start[1], 1, clock, FULL_SET)
    elif clock < CAUGHT:
        key_ring(*RING_FLIGHT.place(clock), 1, clock, FULL_SET)
    elif at is not None:
        key_ring(at[0], at[1] - 56, 1, clock, FULL_SET)
        jingle(at[0], at[1] - 46, clock, BONE)
        notes(at[0] + 16, at[1] - 50, clock - CAUGHT, 16, GOLD)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    tumbler(HOME_MOVES, clock, START_TEETH)
    snow(clock // 2, 0, QUAY_Y, BONE)


JINGLE = Shot(
    200,
    jingling,
    (),
    ("THEN: A JINGLE IN THE DARK.", "SEVEN KEYS. ONE TUNE. CLICK."),
    "T240 Q100 @1 V30 O7 L64 C R C R C",
)
HOMECOMING = Shot(
    180,
    home,
    (),
    ("HOME. AND NOBODY GOT LOCKED OUT.", "TUMBLER IS BACK ON HER HOOK."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            beaten,
            (),
            ("THE LOCKWARDEN IS BEATEN.", "THE KEY RING, BACK TOGETHER."),
            "T240 Q100 @1 V80 O5 L32 EG+B>EG+B>E4",
        ),
        Shot(
            190,
            curled,
            (),
            ("ON THE STEP, SMUDGE CURLS UP SMALL.", "SNOW UP TO HER WHISKERS."),
            "T150 Q100 @0 V36 O5 @ENV1{127,24,0} R8 L8 [E R R R]4",
        ),
        JINGLE,
        Shot(
            210,
            reunion,
            (),
            ("THREE KITTENS TUMBLE OUT.", "SMUDGE PURRS AND RUBS THE KEY."),
            "T240 Q100 @1 V56 O6 L32 C E C E G",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
