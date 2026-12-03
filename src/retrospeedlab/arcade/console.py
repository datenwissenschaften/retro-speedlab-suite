from collections.abc import Iterator
from pathlib import Path

import pyxel

from retrospeedlab.engine.cartridge import Cartridge, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name


def cartridge(slug: str) -> Cartridge:
    return load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, slug))


def frames(cartridge: Cartridge, unlocked: bool, inputs: Iterator[tuple[bool, ...]]) -> Iterator[bytes]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    for buttons in inputs:
        cartridge.step(ram, buttons)
        yield bytes(ram)


def save_png(path: Path, scale: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pyxel.screen.save(str(path), scale)
