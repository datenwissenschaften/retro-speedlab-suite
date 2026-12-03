from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from retrospeedlab.engine.cartridge import BUTTONS, RAM_SIZE, load_cartridge
from retrospeedlab.engine.screen import HEADLESS


class Console:
    def __init__(self, collection: Path, cartridge: str, unlocked: bool) -> None:
        self.name = cartridge
        self.cartridge = load_cartridge(collection, cartridge)
        self.unlocked = unlocked
        self.version = self.cartridge.VERSION
        self.buttons = list(BUTTONS)
        self.ram = bytearray(RAM_SIZE)
        self.reset()

    def reset(self) -> None:
        self.ram[:] = bytes(RAM_SIZE)
        self.cartridge.reset(self.ram, self.unlocked)

    def step(self, buttons: NDArray[np.integer]) -> None:
        if len(buttons) != len(BUTTONS):
            raise ValueError(f"The console has {len(BUTTONS)} buttons, not {len(buttons)}: {buttons}")
        self.cartridge.step(self.ram, tuple(map(bool, buttons.tolist())))

    def state(self) -> bytes:
        return bytes(self.ram)

    def restore(self, state: bytes) -> None:
        if len(state) != RAM_SIZE:
            raise ValueError(f"A savestate holds {RAM_SIZE} bytes of RAM, not {len(state)}")
        self.ram[:] = state

    def get_ram(self) -> NDArray[np.uint8]:
        return np.frombuffer(self.ram, dtype=np.uint8).copy()

    def get_screen(self) -> NDArray[np.uint8]:
        return HEADLESS.picture(self.name, self.cartridge, bytes(self.ram))
