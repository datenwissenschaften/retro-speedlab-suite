from retrospeedlab.games.duskstep.codes import BLOCKED, SPARK, SWAP
from retrospeedlab.games.duskstep.collide import solid_box
from retrospeedlab.games.duskstep.effects import burst, signal
from retrospeedlab.games.duskstep.fox import bump, fox_px, fox_py, layer, screen_spot
from retrospeedlab.games.duskstep.layout import BLOCKED_TIMER, LAYER, SWAP_COOLDOWN, SWAPS
from retrospeedlab.games.duskstep.tuning import BLOCKED_FRAMES, SWAP_FRAMES


def try_swap(ram: bytearray) -> None:
    if ram[SWAP_COOLDOWN]:
        return
    ram[SWAP_COOLDOWN] = SWAP_FRAMES
    here = layer(ram)
    other = 1 - here
    if solid_box(ram, other, fox_px(ram), fox_py(ram)):
        ram[BLOCKED_TIMER] = BLOCKED_FRAMES
        signal(ram, BLOCKED)
        return
    burst(ram, screen_spot(ram, here), SPARK, 4, 2)
    ram[LAYER] = other
    burst(ram, screen_spot(ram, other), SPARK, 4, 2)
    bump(ram, SWAPS)
    signal(ram, SWAP)
