from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.deepset import cartridge
from tests.games.deepset.helpers import FULL_RUN, powered_on, replay

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 60


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_every_moment_of_the_run_draws_a_busy_screen(console: None) -> None:
    for index, ram in enumerate(replay(FULL_RUN, False)):
        if index % DRAW_EVERY:
            continue
        cartridge.draw(ram)
        screen = HEADLESS.screen()
        assert screen.shape == (240, 256, 3)
        assert len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS, index


def test_the_title_screen_draws(console: None) -> None:
    cartridge.draw(bytes(powered_on(False)))

    assert HEADLESS.screen().any()


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in replay(FULL_RUN, False):
        cartridge.play_sound(ram)
