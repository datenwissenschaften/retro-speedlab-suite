from hashlib import sha256
from itertools import islice

from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.games.drumfort import cartridge
from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import TITLE
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.drumfort.bench import COLLECTION, FULL_RUN, powered_on, replay, replayed

SLUG = "drumfort"
SAVE_AT, PLAY_ON = 2400, 1800


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(GAMES_COLLECTION, SLUG))
    assert loaded.TITLE == "Drumfort"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    assert powered_on()[at.MODE] == TITLE


def test_every_sprite_has_a_frame() -> None:
    assert all(width > 0 and height > 0 for _, _, _, width, height in cartridge.SPRITES.values())
    assert {"Winder 1", "Corker 2", "Bulwark 3", "Sparker 2", "Fuse 1", "Ferrox 2"} <= set(cartridge.SPRITES)


def test_the_same_inputs_give_the_same_ram() -> None:
    first = sha256(b"".join(islice(replay(FULL_RUN), SAVE_AT + PLAY_ON))).hexdigest()
    second = sha256(b"".join(islice(replay(FULL_RUN), SAVE_AT + PLAY_ON))).hexdigest()
    assert first == second


def test_a_savestate_resumes_exactly() -> None:
    ram = replayed(FULL_RUN, SAVE_AT)
    restored = bytearray(bytes(ram))
    for buttons in islice(route_frames(load_route(FULL_RUN)), SAVE_AT, SAVE_AT + PLAY_ON):
        cartridge.step(ram, buttons)
        cartridge.step(restored, buttons)
    assert ram == restored
