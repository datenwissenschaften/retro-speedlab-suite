from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.blinkwisp.codes import TITLE
from retrospeedlab.games.blinkwisp.layout import MODE

COLLECTION = GAMES_COLLECTION


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, "retrospeedlab.games.blinkwisp.cartridge")
    assert loaded.TITLE == "Blinkwisp"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    assert ram[MODE] == TITLE


def test_every_sprite_has_a_frame() -> None:
    assert all(width > 0 and height > 0 for _, _, _, width, height in cartridge.SPRITES.values())
