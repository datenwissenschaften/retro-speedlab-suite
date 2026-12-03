from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import DRIFTED, LOST, OVER, SPILL, SPLASHED, SQUASHED, WIN
from retrospeedlab.games.milkhop.layout import DEATH, LIVES, MODE, MODE_TIMER
from retrospeedlab.games.milkhop.tuning import LOST_FRAMES
from tests.games.milkhop.helpers import NOTHING, booted, full_run, press, sink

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


def test_endless_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    ram[LIVES] = 1
    sink(ram)
    press(ram, "", ram[MODE_TIMER])
    assert ram[MODE] == OVER and busy(bytes(ram))


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)


def test_every_mishap_and_the_spilled_crate_draw(console: None) -> None:
    ram = bytearray(full_run()[MISHAP_FRAME])
    for cause in (SQUASHED, SPLASHED, DRIFTED):
        ram[MODE], ram[MODE_TIMER], ram[DEATH] = LOST, LOST_FRAMES // 2, cause
        assert busy(bytes(ram))
    ram[MODE] = SPILL
    assert busy(bytes(ram))
