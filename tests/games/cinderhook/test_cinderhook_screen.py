from collections.abc import Iterator

import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.cinderhook import cartridge
from tests.games.cinderhook.helpers import powered_on


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_the_title_screen_draws(console: None) -> None:
    cartridge.draw(bytes(powered_on()))

    assert HEADLESS.screen().any()
