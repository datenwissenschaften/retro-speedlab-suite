from retrospeedlab.engine.cartridge import RAM_SIZE, load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.codes import TITLE
from retrospeedlab.games.quilt_night.layout import MODE, PARTICLE_NEXT, QUILT_SPLITS, SPLIT_SIZE
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN
from tests.games.quilt_night.helpers import booted

COLLECTION = GAMES_COLLECTION
SLUG = "quilt_night"
BANK_SIZE = 256


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == "Quilt Night"
    assert loaded.RAM_SIZE == RAM_SIZE


def test_reset_shows_the_title_screen() -> None:
    assert booted(False)[MODE] == TITLE


def test_the_ram_layout_fits_the_cartridge() -> None:
    assert PARTICLE_NEXT < QUILT_SPLITS
    assert QUILT_SPLITS + len(CAMPAIGN) * SPLIT_SIZE <= cartridge.RAM_SIZE


def test_every_sprite_sits_inside_its_image_bank() -> None:
    for name, (bank, x, y, width, height) in cartridge.SPRITES.items():
        assert 0 <= bank <= 2, name
        assert width > 0 and height > 0, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name
