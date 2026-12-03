import io

import numpy as np
from PIL import Image

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.sprites import sprite_images
from tests.engine.test_console import DEMO, DOT_COLOR


def test_every_named_sprite_renders_to_a_png_with_colour_0_transparent():
    images = sprite_images(DEMO_COLLECTION, DEMO)

    dot = np.asarray(Image.open(io.BytesIO(images["dot"])))
    assert list(images) == ["dot"]
    assert dot.shape == (4, 4, 4)
    assert dot[0, 0, 3] == 0
    assert tuple(dot[1, 1]) == ((DOT_COLOR >> 16) & 255, (DOT_COLOR >> 8) & 255, DOT_COLOR & 255, 255)
