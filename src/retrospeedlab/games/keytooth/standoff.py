import pyxel

from retrospeedlab.games.keytooth.cast import FULL_SET, move, tumbler, walk
from retrospeedlab.games.keytooth.keyring import jingle, key_ring
from retrospeedlab.games.keytooth.palette import BONE
from retrospeedlab.games.keytooth.tuning import START_TEETH
from retrospeedlab.games.keytooth.vault import FLOOR_TOP, RING_ON_DOOR, safe, vault_room, warden
from retrospeedlab.games.shared.cutscene import Move

WARDEN_SPOT = (136, 132)
STOMP_EVERY = 60
STANDOFF_Y = FLOOR_TOP + 76
STANDOFF: tuple[Move, ...] = (
    *walk((-16, STANDOFF_Y), (52, STANDOFF_Y), (0, 48), "Tine side", False),
    move("Tine down", (52, STANDOFF_Y), (52, STANDOFF_Y), (48, 110), 0, False),
    move("Tine bite", (52, STANDOFF_Y), (52, STANDOFF_Y), (110, 190), 0, False),
)


def standoff(clock: int) -> None:
    stomp = clock % STOMP_EVERY < 6 and clock > 30
    if stomp:
        pyxel.camera(clock % 2 * 4 - 2, 1)
    vault_room(clock)
    safe(0, clock)
    key_ring(*RING_ON_DOOR, 1, clock, FULL_SET)
    lift = 0 if stomp else round(pyxel.sin(clock * 5) * 3)
    warden(WARDEN_SPOT[0], WARDEN_SPOT[1] + lift, clock, 0)
    jingle(*RING_ON_DOOR, clock, BONE)
    tumbler(STANDOFF, clock, START_TEETH)
