import json

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.lake.mining.replay import clocked_by


def test_a_game_of_the_collection_is_clocked_from_its_cartridge_module():
    cartridge = cartridge_name(GAMES_COLLECTION, "blinkwisp")

    assert json.loads(clocked_by(cartridge, b""))["cartridge"] == cartridge
