from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.codes import HURT, OVER, PLAY
from retrospeedlab.games.goose_joust.harm import tumble
from retrospeedlab.games.goose_joust.layout import LIVES, MODE
from tests.games.goose_joust.helpers import booted, full_run, press, until, until_play

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 197
TITLE_WAIT = 30
OVER_LIMIT = 300


def busy(ram: bytes) -> bool:
    cartridge.draw(ram)
    screen = HEADLESS.screen()
    return screen.shape == (240, 256, 3) and len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def endless_game_over() -> bytearray:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    until_play(ram)
    ram[LIVES] = 1
    assert tumble(ram, None) == HURT
    return until(ram, "", lambda now: now[MODE] == OVER, OVER_LIMIT)


def test_every_moment_of_the_run_draws_a_busy_screen(console: None) -> None:
    for index, ram in enumerate(full_run()):
        if index % DRAW_EVERY == 0:
            assert busy(ram), index


def test_the_title_screen_draws_locked_and_unlocked(console: None) -> None:
    for unlocked in (False, True):
        assert busy(bytes(booted(unlocked)))


def test_endless_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    assert busy(bytes(until_play(ram))) and ram[MODE] == PLAY
    assert busy(bytes(endless_game_over()))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)
