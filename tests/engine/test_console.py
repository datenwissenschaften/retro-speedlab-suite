import numpy as np
import pytest

from retrospeedlab.engine.cartridge import BUTTONS, PALETTE, SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.engine.collection import DEMO_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console

DEMO = cartridge_name(DEMO_COLLECTION, "walk")
RIGHT = np.array([name == "RIGHT" for name in BUTTONS], dtype=np.int8)
LEFT = np.array([name == "LEFT" for name in BUTTONS], dtype=np.int8)
DOT_COLOR = PALETTE[7]


def walked(console: Console, pressed: list[np.ndarray]) -> bytes:
    for buttons in pressed:
        console.step(buttons)
    return console.state()


def test_power_on_puts_the_dot_at_its_start():
    assert Console(DEMO_COLLECTION, DEMO, False).get_ram()[0] == 16


def test_a_savestate_restores_the_exact_ram_and_what_follows():
    console = Console(DEMO_COLLECTION, DEMO, False)
    saved = walked(console, [RIGHT] * 30)
    later = walked(console, [RIGHT, LEFT, RIGHT] * 10)
    console.restore(saved)
    assert console.state() == saved
    assert walked(console, [RIGHT, LEFT, RIGHT] * 10) == later


def test_the_same_buttons_reach_the_same_ram():
    pressed = [RIGHT] * 50 + [LEFT] * 7 + [RIGHT] * 200
    assert walked(Console(DEMO_COLLECTION, DEMO, False), pressed) == walked(
        Console(DEMO_COLLECTION, DEMO, False), pressed
    )
    assert walked(Console(DEMO_COLLECTION, DEMO, False), pressed)[1] == 1


def test_reset_powers_on_again():
    console = Console(DEMO_COLLECTION, DEMO, False)
    power_on = console.state()
    walked(console, [RIGHT] * 9)
    console.reset()
    assert console.state() == power_on


def test_the_screen_shows_the_dot_where_the_ram_puts_it():
    console = Console(DEMO_COLLECTION, DEMO, False)
    walked(console, [RIGHT] * 10)
    screen = console.get_screen()
    assert screen.shape == (SCREEN_HEIGHT, SCREEN_WIDTH, 3)
    assert screen.dtype == np.uint8
    assert tuple(screen[121, 27]) == ((DOT_COLOR >> 16) & 255, (DOT_COLOR >> 8) & 255, DOT_COLOR & 255)
    assert tuple(screen[121, 20]) != tuple(screen[121, 27])


def test_a_savestate_of_the_wrong_size_is_rejected():
    with pytest.raises(ValueError, match="savestate"):
        Console(DEMO_COLLECTION, DEMO, False).restore(bytes(3))
