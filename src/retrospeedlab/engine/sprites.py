import io
from pathlib import Path

import numpy as np
import pyxel
from PIL import Image

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.screen import HEADLESS, rgb_palette

TRANSPARENT = 0
OPAQUE = 255
PNG = "PNG"


def sprite_png(bank: int, x: int, y: int, width: int, height: int) -> bytes:
    image = pyxel.images[bank]
    indices = np.frombuffer(image.data_ptr(), dtype=np.uint8).reshape(image.height, image.width)
    sprite = indices[y : y + height, x : x + width]
    if sprite.shape != (height, width):
        raise ValueError(f"The sprite at {x}, {y} of {width}x{height} leaves image bank {bank}")
    alpha = np.where(sprite == TRANSPARENT, 0, OPAQUE).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(np.dstack([rgb_palette()[sprite], alpha])).save(buffer, format=PNG)
    return buffer.getvalue()


def sprite_images(collection: Path, name: str) -> dict[str, bytes]:
    cartridge = load_cartridge(collection, name)
    HEADLESS.stage(name, cartridge)
    return {sprite: sprite_png(*box) for sprite, box in cartridge.SPRITES.items()}
