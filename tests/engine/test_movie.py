from pathlib import Path

import msgspec
import numpy as np
import pytest

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import decode, encode, load_movie, record, replay
from tests.engine.test_console import DEMO, LEFT, RIGHT


def test_buttons_survive_the_movie_encoding():
    pressed = np.array([RIGHT, LEFT, RIGHT + LEFT, np.zeros_like(RIGHT)], dtype=np.int8)
    assert np.array_equal(decode(encode(pressed)), pressed)


def test_a_saved_movie_replays_to_the_ram_it_recorded(tmp_path: Path):
    console = Console(DEMO_COLLECTION, DEMO, False)
    console.step(RIGHT)
    pressed = np.array([RIGHT] * 40 + [LEFT] * 5 + [RIGHT] * 20, dtype=np.int8)
    movie = record(console, pressed)
    (tmp_path / "walk.movie").write_bytes(msgspec.msgpack.encode(movie))
    *_, replayed = replay(load_movie(tmp_path / "walk.movie"), DEMO_COLLECTION, False)
    assert replayed.state() == console.state()
    assert len(movie.frames) == len(pressed)


def test_a_movie_of_another_version_replays_only_when_asked_to(tmp_path: Path):
    movie = msgspec.structs.replace(
        record(Console(DEMO_COLLECTION, DEMO, False), np.array([RIGHT] * 3)), version="0.9.0"
    )
    with pytest.raises(ValueError, match="0.9.0"):
        next(replay(movie, DEMO_COLLECTION, False))
    *_, replayed = replay(movie, DEMO_COLLECTION, True)
    assert replayed.get_ram()[0] == 19
