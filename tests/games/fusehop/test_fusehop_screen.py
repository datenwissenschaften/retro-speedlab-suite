from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.codes import COLLAPSE, CRAWLER, LOST, OVER, WIN
from retrospeedlab.games.fusehop.layout import FOE_KIND, FOE_X, FOE_Y, FOES, HERO_X, HERO_Y, LIVES, MODE, MODE_TIMER
from retrospeedlab.games.fusehop.tuning import LOST_FRAMES
from tests.games.fusehop.helpers import NOTHING, booted, full_run, press, until_play

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 97
TITLE_WAIT = 30
LOSS_LIMIT = 200
MIDWAY = 600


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


def test_the_finale_and_the_win_screen_draw(console: None) -> None:
    ram = bytearray(full_run()[-1])
    while ram[MODE] != WIN:
        assert busy(bytes(ram))
        cartridge.step(ram, NOTHING)
    assert busy(bytes(ram))


def test_endless_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    until_play(ram)
    ram[LIVES] = 1
    ram[FOES + FOE_KIND], ram[FOES + FOE_X], ram[FOES + FOE_Y] = CRAWLER, ram[HERO_X], ram[HERO_Y]
    for _ in range(LOSS_LIMIT):
        if ram[MODE] == OVER:
            break
        press(ram, "", 1)
    assert ram[MODE] == OVER and busy(bytes(ram))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)


def test_a_fall_and_a_cave_in_draw(console: None) -> None:
    ram = bytearray(full_run()[MIDWAY])
    for mode in (LOST, COLLAPSE):
        ram[MODE], ram[MODE_TIMER] = mode, LOST_FRAMES // 2
        assert busy(bytes(ram))
