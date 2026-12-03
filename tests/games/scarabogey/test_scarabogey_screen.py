from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.codes import AIM, CROWNED, INTRO, METER, ROLL, SUNK, WIN
from retrospeedlab.games.scarabogey.layout import MODE
from retrospeedlab.games.scarabogey.sheet import SPRITES
from tests.games.scarabogey.helpers import full_run, powered_on

BANK_SIZE = 256
BUSY_SCREEN_COLORS = 10
SOUND_STRIDE = 5


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def first_in(mode: int) -> bytes:
    return next(ram for ram in full_run() if ram[MODE] == mode)


def colours() -> int:
    return len(np.unique(HEADLESS.screen().reshape(-1, 3), axis=0))


def test_draw_paints_a_busy_hole(console: None) -> None:
    rolling = [ram for ram in full_run() if ram[MODE] == ROLL]
    cartridge.draw(rolling[len(rolling) // 2])
    assert HEADLESS.screen().shape == (240, 256, 3)
    assert colours() >= BUSY_SCREEN_COLORS


def test_every_screen_draws(console: None) -> None:
    modes = (INTRO, AIM, METER, ROLL, SUNK, CROWNED)
    screens = (powered_on(False), powered_on(True), *(first_in(mode) for mode in modes))
    for ram in (*screens, full_run()[-1]):
        cartridge.draw(bytes(ram))
        assert HEADLESS.screen().any()
    assert full_run()[-1][MODE] == WIN


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in SPRITES.items():
        assert 0 <= bank <= 2, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


def test_play_sound_handles_the_run(console: None) -> None:
    for ram in full_run()[::SOUND_STRIDE]:
        cartridge.play_sound(ram)
