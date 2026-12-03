import time

from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.codes import PLAY, TITLE
from retrospeedlab.games.goose_joust.layout import MODE
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.goose_joust.helpers import FULL_RUN, booted, full_run

COLLECTION = GAMES_COLLECTION
SLUG = "goose_joust"
BANK_SIZE = 256
TIMED_FRAMES = 3000
FRAME_BUDGET = 0.0015
SHORTEST, LONGEST = 270 * 60, 330 * 60


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == "Goose Joust"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    assert booted(False)[MODE] == TITLE


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in cartridge.SPRITES.items():
        assert 0 <= bank <= 2, name
        assert width > 0 and height > 0, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


def test_the_full_route_takes_five_minutes() -> None:
    assert SHORTEST <= len(full_run()) <= LONGEST


def test_a_frame_of_the_run_steps_fast() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    start = next(index for index, ram in enumerate(full_run()) if ram[MODE] == PLAY)
    ram = bytearray(full_run()[start])
    started = time.perf_counter()
    for buttons in inputs[start + 1 : start + 1 + TIMED_FRAMES]:
        cartridge.step(ram, buttons)

    assert (time.perf_counter() - started) / TIMED_FRAMES < FRAME_BUDGET
