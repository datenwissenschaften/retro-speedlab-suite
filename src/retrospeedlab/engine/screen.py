import numpy as np
import pyxel
from numpy.typing import NDArray

from retrospeedlab.engine.cartridge import SCREEN_HEIGHT, SCREEN_WIDTH, Cartridge
from retrospeedlab.engine.stage import prepare, start_pyxel

RED_SHIFT, GREEN_SHIFT = 16, 8
CHANNEL = 0xFF


def rgb_palette() -> NDArray[np.uint8]:
    colors = np.asarray(list(pyxel.colors), dtype=np.uint32)
    channels = np.stack([colors >> RED_SHIFT, colors >> GREEN_SHIFT, colors], axis=1) & CHANNEL
    return channels.astype(np.uint8)


class HeadlessPyxel:
    def __init__(self) -> None:
        self.started = False
        self.prepared: str | None = None

    def stage(self, name: str, cartridge: Cartridge) -> None:
        if not self.started:
            start_pyxel(cartridge, True)
            self.started = True
        if self.prepared != name:
            prepare(cartridge)
            self.prepared = name

    def picture(self, name: str, cartridge: Cartridge, ram: bytes) -> NDArray[np.uint8]:
        self.stage(name, cartridge)
        cartridge.draw(ram)
        return self.screen()

    def screen(self) -> NDArray[np.uint8]:
        indices = np.frombuffer(pyxel.screen.data_ptr(), dtype=np.uint8).reshape(SCREEN_HEIGHT, SCREEN_WIDTH)
        return rgb_palette()[indices]


HEADLESS = HeadlessPyxel()
