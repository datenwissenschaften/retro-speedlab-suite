from retrospeedlab.games.drumfort.codes import MUSIC
from retrospeedlab.games.drumfort.effects import signal
from retrospeedlab.games.drumfort.layout import MODE, MODE_TIMER


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)
