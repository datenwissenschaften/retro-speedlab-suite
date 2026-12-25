from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.comet_courier.codes import PLAY
from retrospeedlab.games.comet_courier.layout import MODE
from tests.games.comet_courier.helpers import FULL_RUN, replay

BUSY_SCREEN_COLORS = 8
PLAY_FRAME = 600


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def frame_at(index: int) -> bytes:
    for number, ram in enumerate(replay(FULL_RUN)):
        if number == index:
            return ram
    raise IndexError(f"The run has fewer than {index} frames")


def test_draw_paints_a_busy_play_screen(console: None) -> None:
    ram = frame_at(PLAY_FRAME)
    assert ram[MODE] == PLAY
    cartridge.draw(ram)
    screen = HEADLESS.screen()

    assert screen.shape == (240, 256, 3)
    assert len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


def test_the_title_screen_draws(console: None) -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    cartridge.draw(bytes(ram))

    assert HEADLESS.screen().any()


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in replay(FULL_RUN):
        cartridge.play_sound(ram)
