import json
import sys
from pathlib import Path

from retrospeedlab.engine.cartridge import FRAME_RATE, RAM_SIZE, Cartridge, load_cartridge
from retrospeedlab.engine.pad import unpacked

MAX_MINUTES = 30
SECONDS_PER_MINUTE = 60
MAX_FRAMES = int(MAX_MINUTES * SECONDS_PER_MINUTE * FRAME_RATE)


def won_at(cartridge: Cartridge, inputs: bytes) -> int | None:
    ram = bytearray(RAM_SIZE)
    cartridge.reset(ram, False)
    for frame, pressed in enumerate(inputs, 1):
        cartridge.step(ram, unpacked(pressed))
        if cartridge.won(bytes(ram)):
            return frame
    return None


def verified(collection: Path, name: str, inputs: bytes) -> dict[str, str | int | None]:
    if len(inputs) > MAX_FRAMES:
        raise ValueError(f"A run of {len(inputs)} frames is longer than the {MAX_FRAMES} frames a replay verifies")
    cartridge = load_cartridge(collection, name)
    return {"cartridge": name, "version": cartridge.VERSION, "won_at": won_at(cartridge, inputs)}


def collection_of(name: str) -> Path:
    return Path.cwd().joinpath(*name.split(".")[:-2])


if __name__ == "__main__":
    sys.stdout.write(json.dumps(verified(collection_of(sys.argv[1]), sys.argv[1], sys.stdin.buffer.read())))
