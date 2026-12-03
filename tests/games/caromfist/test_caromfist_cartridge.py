import time

from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.codes import TITLE
from retrospeedlab.games.caromfist.layout import HEALTH, MODE
from retrospeedlab.games.caromfist.tuning import FULL_HEALTH
from tests.games.caromfist.helpers import booted, engaged
from tests.games.caromfist.pilot import BUTTONS, brawl

COLLECTION = GAMES_COLLECTION
SLUG = "caromfist"
BANK_SIZE = 256
TIMED_FRAMES = 1500
FRAME_BUDGET = 0.0015


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == "Caromfist"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    assert booted(False)[MODE] == TITLE


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in cartridge.SPRITES.items():
        assert 0 <= bank <= 2, name
        assert width > 0 and height > 0, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


def test_a_brawl_frame_steps_fast() -> None:
    ram = engaged()
    presses: list[tuple[bool, ...]] = []
    for _ in range(TIMED_FRAMES):
        presses.append(BUTTONS[brawl(ram)])
        ram[HEALTH] = FULL_HEALTH
        cartridge.step(ram, presses[-1])
    ram = engaged()
    started = time.perf_counter()
    for buttons in presses:
        ram[HEALTH] = FULL_HEALTH
        cartridge.step(ram, buttons)

    assert (time.perf_counter() - started) / TIMED_FRAMES < FRAME_BUDGET
