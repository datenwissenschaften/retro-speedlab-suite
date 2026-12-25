import pytest

from retrospeedlab.backend.releases.changelog import headline, read_notes
from retrospeedlab.engine.cartridge import load_cartridge, on_title
from retrospeedlab.engine.collection import GAMES_COLLECTION, CollectionGame, cartridge_name, load_collection

GAMES = load_collection(GAMES_COLLECTION).games


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_the_cartridge_follows_the_console_contract(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    ram = bytearray(loaded.RAM_SIZE)
    loaded.reset(ram, False)

    assert (loaded.TITLE, loaded.VERSION) == (game.title, game.version)
    assert on_title(bytes(ram))


def test_the_collection_numbers_its_games_in_order() -> None:
    assert [game.number for game in GAMES] == list(range(1, len(GAMES) + 1))


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_every_game_version_has_changelog_notes_that_open_with_a_short_headline(game: CollectionGame) -> None:
    assert headline(read_notes(game.slug, game.version))
