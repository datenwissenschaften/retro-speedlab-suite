from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.codes import OVER
from retrospeedlab.games.hailward.layout import LIGHT_MASK, MODE
from tests.games.hailward.helpers import booted, endless_at, full_run, press

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 97


def busy(ram: bytes) -> bool:
    cartridge.draw(ram)
    screen = HEADLESS.screen()
    return screen.shape == (240, 256, 3) and len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_every_moment_of_the_run_draws_a_busy_screen(console: None) -> None:
    for index, ram in enumerate(full_run()):
        if index % DRAW_EVERY == 0:
            assert busy(ram), index


def test_the_title_screen_draws_locked_and_unlocked(console: None) -> None:
    for unlocked in (False, True):
        assert busy(bytes(booted(unlocked)))


def test_endless_and_its_dark_ending_draw(console: None) -> None:
    ram = endless_at(0x2F00, 5)
    assert busy(bytes(ram))
    ram[LIGHT_MASK] = 0
    while ram[MODE] != OVER:
        press(ram, "", 1)
    assert busy(bytes(ram))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)
