from collections.abc import Iterator
from pathlib import Path

import msgspec
import numpy as np
from numpy.typing import NDArray

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.pad import FRAME_BUTTONS

NO_BUTTON = [index for index, name in enumerate(BUTTONS) if name is None]
BIT_ORDER = "little"


class Movie(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    cartridge: str
    version: str
    start: bytes
    frames: bytes


def encode(pressed: NDArray[np.integer]) -> bytes:
    buttons = np.asarray(pressed).reshape(-1, len(BUTTONS))
    if buttons[:, NO_BUTTON].any():
        raise ValueError(f"A movie frame presses a slot of {BUTTONS} that is no button")
    return np.packbits(buttons[:, list(FRAME_BUTTONS)].astype(bool), axis=1, bitorder=BIT_ORDER).tobytes()


def decode(frames: bytes) -> NDArray[np.int8]:
    bits = np.unpackbits(np.frombuffer(frames, dtype=np.uint8)[:, np.newaxis], axis=1, bitorder=BIT_ORDER)
    pressed = np.zeros((len(frames), len(BUTTONS)), dtype=np.int8)
    pressed[:, list(FRAME_BUTTONS)] = bits
    return pressed


def load_movie(path: Path) -> Movie:
    return msgspec.msgpack.decode(path.read_bytes(), type=Movie)


def record(console: Console, pressed: NDArray[np.integer]) -> Movie:
    start = console.state()
    for buttons in pressed:
        console.step(buttons)
    return Movie(console.name, console.version, start, encode(pressed))


def replay(movie: Movie, collection: Path, across_versions: bool) -> Iterator[Console]:
    console = Console(collection, movie.cartridge, False)
    if console.version != movie.version and not across_versions:
        raise ValueError(
            f"The movie plays {movie.cartridge} {movie.version}, not the collection's {console.version};"
            " replay it across versions to play it anyway"
        )
    console.restore(movie.start)
    for buttons in decode(movie.frames):
        console.step(buttons)
        yield console
