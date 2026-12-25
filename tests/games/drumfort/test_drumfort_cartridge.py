from hashlib import sha256
from itertools import islice

from retrospeedlab.games.drumfort import cartridge
from tests.games.drumfort.bench import FULL_RUN, replay

SAVE_AT, PLAY_ON = 2400, 1800


def test_the_sheet_holds_every_foe_sprite() -> None:
    assert {"Winder 1", "Corker 2", "Bulwark 3", "Sparker 2", "Fuse 1", "Ferrox 2"} <= set(cartridge.SPRITES)


def test_the_same_inputs_give_the_same_ram() -> None:
    first = sha256(b"".join(islice(replay(FULL_RUN), SAVE_AT + PLAY_ON))).hexdigest()
    second = sha256(b"".join(islice(replay(FULL_RUN), SAVE_AT + PLAY_ON))).hexdigest()
    assert first == second
