from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.duskstep import cartridge
from retrospeedlab.games.duskstep.campaign import FINALE_ROUTE
from retrospeedlab.games.duskstep.codes import DROP, FELL, LOST, OVER, SPIKED, WIN
from retrospeedlab.games.duskstep.layout import DEATH, FOX_Y, GROUNDED, LIVES, MODE, MODE_TIMER, ROUTE
from retrospeedlab.games.duskstep.transitions import begin_route
from retrospeedlab.games.duskstep.tuning import BAND_HEIGHT, LOST_FRAMES, SUBPIXELS
from retrospeedlab.games.shared.ram import set_word
from tests.games.duskstep.helpers import NOTHING, booted, full_run, playing, press

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 97
TITLE_WAIT = 30
MISHAP_FRAME = 600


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


def test_the_chase_draws_the_magpie(console: None) -> None:
    ram = playing()
    ram[ROUTE] = FINALE_ROUTE
    begin_route(ram)
    press(ram, "", ram[MODE_TIMER] + 1)
    assert busy(bytes(ram))


def test_endless_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    press(ram, "", ram[MODE_TIMER])
    ram[LIVES], ram[GROUNDED] = 1, 0
    set_word(ram, FOX_Y, BAND_HEIGHT * SUBPIXELS)
    press(ram, "", LOST_FRAMES + 1)
    assert ram[MODE] == OVER and busy(bytes(ram))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)


def test_every_mishap_and_the_dropped_parcel_draw(console: None) -> None:
    ram = bytearray(full_run()[MISHAP_FRAME])
    for cause in (FELL, SPIKED):
        ram[MODE], ram[MODE_TIMER], ram[DEATH] = LOST, LOST_FRAMES // 2, cause
        assert busy(bytes(ram))
    ram[MODE] = DROP
    assert busy(bytes(ram))
