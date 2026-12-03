from itertools import repeat

import pytest

from retrospeedlab.arcade.console import cartridge, frames
from retrospeedlab.arcade.site import site_games
from retrospeedlab.engine.cartridge import BUTTONS, on_title

SLUGS = [game.slug for game in site_games()]
IDLE = (False,) * len(BUTTONS)
TITLE_FRAMES = 1200
TAP_EVERY = 2


def pressed(name: str) -> tuple[bool, ...]:
    return tuple(slot == name for slot in BUTTONS)


def first_frame_off_the_title(slug: str, button: str) -> bytes:
    taps = (pressed(button) if frame % TAP_EVERY else IDLE for frame in range(TITLE_FRAMES))
    for ram in frames(cartridge(slug), True, taps):
        if not on_title(ram):
            return ram
    raise AssertionError(f"{button} never leaves the title of {slug}")


@pytest.mark.parametrize("slug", SLUGS)
@pytest.mark.parametrize("unlocked", [False, True])
def test_the_title_holds_until_a_button_starts_a_run(slug: str, unlocked: bool) -> None:
    assert all(on_title(ram) for ram in frames(cartridge(slug), unlocked, repeat(IDLE, TITLE_FRAMES)))


@pytest.mark.parametrize("slug", SLUGS)
def test_start_leaves_the_title_into_the_campaign(slug: str) -> None:
    assert not cartridge(slug).endless(first_frame_off_the_title(slug, "START"))


@pytest.mark.parametrize("slug", SLUGS)
def test_select_leaves_the_title_into_endless_once_unlocked(slug: str) -> None:
    assert cartridge(slug).endless(first_frame_off_the_title(slug, "SELECT"))
