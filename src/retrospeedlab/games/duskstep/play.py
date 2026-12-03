from retrospeedlab.games.duskstep.codes import FALL, FELL, LOST, SHARD, SPARK, SPIKE
from retrospeedlab.games.duskstep.effects import burst, shake, signal
from retrospeedlab.games.duskstep.fox import fox_px, layer, screen_spot
from retrospeedlab.games.duskstep.layout import DEATH, LIVES
from retrospeedlab.games.duskstep.magpie import caught, fly
from retrospeedlab.games.duskstep.stage import at_finale, in_endless, route_end
from retrospeedlab.games.duskstep.stride import update_fox
from retrospeedlab.games.duskstep.transitions import finish_route, pass_checkpoint, switch
from retrospeedlab.games.duskstep.tuning import LOST_FRAMES, SHAKE_FRAMES


def mishap(ram: bytearray, cause: int) -> None:
    ram[LIVES], ram[DEATH] = max(0, ram[LIVES] - 1), cause
    shake(ram, SHAKE_FRAMES)
    if cause == FELL:
        signal(ram, FALL)
    else:
        burst(ram, screen_spot(ram, layer(ram)), SHARD, 14, 2)
        burst(ram, screen_spot(ram, layer(ram)), SPARK, 6, 3)
        signal(ram, SPIKE)
    switch(ram, LOST, LOST_FRAMES)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    cause = update_fox(ram, held, pressed)
    if cause:
        mishap(ram, cause)
        return
    pass_checkpoint(ram)
    if at_finale(ram):
        fly(ram)
        if caught(ram):
            finish_route(ram)
    elif not in_endless(ram) and fox_px(ram) >= route_end(ram):
        finish_route(ram)
