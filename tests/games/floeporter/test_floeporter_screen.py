from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.codes import MELT, OVER
from retrospeedlab.games.floeporter.layout import MODE, THAW
from retrospeedlab.games.shared.ram import set_word
from tests.games.floeporter.helpers import booted, full_run, press, until_play

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 97
TITLE_WAIT = 30
MELT_WAIT = 200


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


def test_endless_its_melt_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    until_play(ram)
    set_word(ram, THAW, 1)
    press(ram, "", 1)
    assert ram[MODE] == MELT and busy(bytes(ram))
    press(ram, "", MELT_WAIT)
    assert ram[MODE] == OVER and busy(bytes(ram))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)
