from retrospeedlab.games.saltskid.codes import BRINE, DROPLET, DUST, FLAME, SPRAY
from retrospeedlab.games.saltskid.effects import mark, particle
from retrospeedlab.games.saltskid.handling import ROUGH
from retrospeedlab.games.saltskid.layout import FRAME
from retrospeedlab.games.saltskid.skiff import Skiff
from retrospeedlab.games.saltskid.tuning import SLIP_MIN

SKID_MARK, SAIL_MARK = 1, 2
SPRAY_EVERY = 2
MARK_EVERY = 3
DUST_EVERY = 4
DROP_EVERY = 3
MOVING = 100


def spray(ram: bytearray, skiff: Skiff, kind: int) -> None:
    if skiff.air:
        return
    frame = ram[FRAME]
    x, y = skiff.stern()
    if skiff.drifting and abs(skiff.slip) >= SLIP_MIN:
        if frame % SPRAY_EVERY == 0:
            particle(ram, x, y, DUST if kind in ROUGH else SPRAY)
        if frame % MARK_EVERY == 0:
            mark(ram, x, y, SKID_MARK)
    elif skiff.boost:
        if frame % SPRAY_EVERY == 0:
            particle(ram, x, y, FLAME)
        if frame % MARK_EVERY == 0:
            mark(ram, x, y, SAIL_MARK)
    elif kind in ROUGH and skiff.speed > MOVING and frame % DUST_EVERY == 0:
        particle(ram, x, y, DUST)
    elif kind == BRINE and skiff.speed > MOVING and frame % DROP_EVERY == 0:
        particle(ram, x, y, DROPLET)
