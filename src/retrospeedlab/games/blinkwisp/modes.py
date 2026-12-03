from retrospeedlab.games.blinkwisp.codes import MUSIC
from retrospeedlab.games.blinkwisp.effects import signal
from retrospeedlab.games.blinkwisp.layout import MODE, MODE_TIMER


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)
