import random
from importlib import import_module
from typing import Any

import msgspec
import pytest

from retrospeedlab.backend.releases.changelog import headline, read_notes
from retrospeedlab.engine.cartridge import MODE_ADDRESS, Cartridge, load_cartridge, on_title
from retrospeedlab.engine.collection import GAMES_COLLECTION, CollectionGame, cartridge_name, load_collection
from retrospeedlab.games.shared.pad import buttons_of
from tests.games.test_speedrun import FIRST_MODES, opening_mode

GAMES = load_collection(GAMES_COLLECTION).games
IMAGE_BANKS, BANK_SIZE = 3, 256
TITLE_WAIT, SELECT_TAPS, WATCHED_FRAMES = 30, 5, 600
# A minute of endless under a seeded pad: each press held for a few frames, as a player would.
REPLAYED_FRAMES, MASHED_HOLD = 3600, (4, 40)
MASHED_PRESSES = ("", "A", "B", "LEFT", "RIGHT", "UP", "DOWN", "RIGHT+A", "LEFT+A", "UP+A", "DOWN+B")


def played(loaded: Cartridge, unlocked: bool, presses: list[str]) -> list[bytes]:
    ram = bytearray(loaded.RAM_SIZE)
    loaded.reset(ram, unlocked)
    frames: list[bytes] = []
    for names in presses:
        loaded.step(ram, buttons_of(names))
        frames.append(bytes(ram))
    return frames


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_the_cartridge_follows_the_console_contract(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    ram = bytearray(loaded.RAM_SIZE)
    loaded.reset(ram, False)

    assert (loaded.TITLE, loaded.VERSION) == (game.title, game.version)
    assert on_title(bytes(ram))


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_every_sprite_sits_inside_its_image_bank(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    for name, (bank, x, y, width, height) in loaded.SPRITES.items():
        assert bank < IMAGE_BANKS, name
        assert x + width <= BANK_SIZE and y + height <= BANK_SIZE, name


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_select_on_the_locked_title_changes_nothing(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    presses = [""] * TITLE_WAIT + ["SELECT", ""] * SELECT_TAPS + [""] * WATCHED_FRAMES
    pressed, idle = played(loaded, False, presses), played(loaded, False, [""] * len(presses))

    for names, after, before in zip(presses, pressed, idle):
        # A SELECT frame may differ only in the byte that latches the pad.
        assert sum(a != b for a, b in zip(after, before)) <= (names == "SELECT")
    assert on_title(pressed[-1]) and not loaded.endless(pressed[-1])


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_select_on_the_unlocked_title_starts_endless(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    endless = played(loaded, True, [""] * TITLE_WAIT + ["SELECT"])[-1]
    campaign = played(loaded, True, [""] * TITLE_WAIT + ["START"])[-1]

    assert loaded.endless(endless) and not loaded.won(endless) and loaded.level(endless) == 0
    codes = import_module(f"retrospeedlab.games.{game.slug}.codes")
    assert campaign[MODE_ADDRESS] == getattr(codes, opening_mode(game.slug)) and not loaded.endless(campaign)
    assert endless[MODE_ADDRESS] == getattr(codes, FIRST_MODES[game.slug])


def mashed(seed: str, frames: int) -> list[str]:
    pad = random.Random(seed)
    presses: list[str] = []
    while len(presses) < frames:
        presses += [pad.choice(MASHED_PRESSES)] * pad.randint(*MASHED_HOLD)
    return presses[:frames]


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_the_same_seed_and_inputs_replay_the_same_run(game: CollectionGame) -> None:
    loaded = load_cartridge(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug))
    presses = [""] * TITLE_WAIT + ["SELECT"] + mashed(game.slug, REPLAYED_FRAMES)
    runs = [played(loaded, True, presses) for _ in range(3)]

    assert runs[0] == runs[1] == runs[2]
    assert all(loaded.endless(ram) for ram in runs[0][TITLE_WAIT:])


def test_a_story_longer_than_ninety_characters_is_refused() -> None:
    long: dict[str, Any] = {**msgspec.structs.asdict(GAMES[0]), "story": "Pip " * 23}
    with pytest.raises(msgspec.ValidationError, match="story"):
        msgspec.convert(long, CollectionGame)


def test_the_collection_numbers_its_games_in_order() -> None:
    assert [game.number for game in GAMES] == list(range(1, len(GAMES) + 1))


@pytest.mark.parametrize("game", GAMES, ids=[game.slug for game in GAMES])
def test_every_game_version_has_changelog_notes_that_open_with_a_short_headline(game: CollectionGame) -> None:
    assert headline(read_notes(game.slug, game.version))
