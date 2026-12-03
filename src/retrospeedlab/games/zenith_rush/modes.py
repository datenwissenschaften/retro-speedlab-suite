from retrospeedlab.games.zenith_rush.codes import MUSIC
from retrospeedlab.games.zenith_rush.effects import signal
from retrospeedlab.games.zenith_rush.layout import MODE, MODE_TIMER


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)
