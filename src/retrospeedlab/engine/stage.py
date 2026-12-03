import os
from pathlib import Path

import pyxel

from retrospeedlab.engine.cartridge import FRAME_RATE, PALETTE, SCREEN_HEIGHT, SCREEN_WIDTH, Assets, Cartridge


def start_pyxel(cartridge: Cartridge, headless: bool) -> None:
    working = Path.cwd()
    pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, title=cartridge.TITLE, fps=round(FRAME_RATE), headless=headless)
    # pyxel.init moves into this file's folder; relative paths given on the command line must keep their meaning
    os.chdir(working)


def prepare(cartridge: Cartridge) -> None:
    pyxel.colors[:] = list(PALETTE)
    if isinstance(cartridge, Assets):
        cartridge.load_assets()
