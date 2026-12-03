import re
import sys
from importlib import import_module, invalidate_caches
from pathlib import Path
from types import ModuleType
from typing import Protocol, cast, runtime_checkable

from retrospeedlab.engine.sources import check_sources, import_root, module_file

BUTTONS: tuple[str | None, ...] = ("B", None, "SELECT", "START", "UP", "DOWN", "LEFT", "RIGHT", "A")
SCREEN_HEIGHT, SCREEN_WIDTH = 240, 256
FRAME_RATE = 60.0
RAM_SIZE = 2048
CARTRIDGE_MODULE = "cartridge"
MODE_ADDRESS, TITLE_MODE = 0, 0
PALETTE: tuple[int, ...] = (
    0x000000,
    0x0000BC,
    0x940084,
    0x00A800,
    0x881400,
    0x0058F8,
    0x3CBCFC,
    0xFCFCFC,
    0xF83800,
    0xE45C10,
    0xF8B800,
    0xB8F818,
    0x00E8D8,
    0x7C7C7C,
    0xF878F8,
    0xFCE0A8,
)
FUNCTIONS = ("reset", "step", "draw", "level", "won", "endless", "hero", "camera", "dead")
SPRITE_FIELDS = 5
SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")


class Cartridge(Protocol):
    @property
    def TITLE(self) -> str: ...

    @property
    def VERSION(self) -> str: ...

    @property
    def RAM_SIZE(self) -> int: ...

    @property
    def SPRITES(self) -> dict[str, tuple[int, int, int, int, int]]: ...

    def reset(self, ram: bytearray, unlocked: bool) -> None: ...

    def step(self, ram: bytearray, buttons: tuple[bool, ...]) -> None: ...

    def draw(self, ram: bytes) -> None: ...

    def level(self, ram: bytes) -> int: ...

    def won(self, ram: bytes) -> bool: ...

    def endless(self, ram: bytes) -> bool: ...

    def hero(self, ram: bytes) -> tuple[int, int, int] | None: ...

    def camera(self, ram: bytes) -> tuple[int, int]: ...

    def dead(self, ram: bytes) -> bool: ...


@runtime_checkable
class Assets(Protocol):
    def load_assets(self) -> None: ...


@runtime_checkable
class Sound(Protocol):
    def play_sound(self, ram: bytes) -> None: ...


@runtime_checkable
class Takes(Protocol):
    @property
    def TAKES(self) -> tuple[str, ...]: ...

    def load_take(self, take: str) -> None: ...


def slug_of(name: str) -> str:
    return name.removesuffix(f".{CARTRIDGE_MODULE}").rpartition(".")[2]


def on_title(ram: bytes) -> bool:
    return ram[MODE_ADDRESS] == TITLE_MODE


def sprite_box(box: object) -> bool:
    if not isinstance(box, tuple):
        return False
    fields = cast(tuple[object, ...], box)
    numbers = [number for number in fields if isinstance(number, int) and number >= 0]
    return len(numbers) == len(fields) == SPRITE_FIELDS and numbers[3] > 0 and numbers[4] > 0


def valid_sprites(sprites: object) -> bool:
    if not isinstance(sprites, dict):
        return False
    entries = cast(dict[object, object], sprites)
    return all(isinstance(name, str) and sprite_box(box) for name, box in entries.items())


def validate(module: ModuleType, name: str) -> None:
    members = vars(module)
    missing = [function for function in FUNCTIONS if function not in members or not callable(members[function])]
    if missing:
        raise ValueError(f"The cartridge {name} has no {', '.join(missing)} function")
    if "TITLE" not in members or not isinstance(members["TITLE"], str):
        raise ValueError(f"The cartridge {name} names no TITLE")
    if "VERSION" not in members or not isinstance(members["VERSION"], str):
        raise ValueError(f"The cartridge {name} names no VERSION")
    if not SEMANTIC_VERSION.fullmatch(members["VERSION"]):
        raise ValueError(f"The cartridge {name} has VERSION {members['VERSION']!r}, not a semantic version like 1.2.0")
    if "RAM_SIZE" not in members or members["RAM_SIZE"] != RAM_SIZE:
        raise ValueError(f"The cartridge {name} must declare RAM_SIZE = {RAM_SIZE}")
    if "SPRITES" not in members or not valid_sprites(members["SPRITES"]):
        raise ValueError(f"The cartridge {name} must name its SPRITES as name: (bank, x, y, width, height)")


def importable(collection: Path) -> None:
    folder = str(import_root(collection))
    if folder not in sys.path:
        sys.path.insert(0, folder)
        invalidate_caches()


def imported_from(module: ModuleType, collection: Path, name: str) -> ModuleType:
    expected = module_file(collection, name).resolve()
    if module.__file__ is None or Path(module.__file__).resolve() != expected:
        raise ImportError(f"{name} is already loaded from {module.__file__}, not from {expected}")
    return module


def load_cartridge(collection: Path, name: str) -> Cartridge:
    check_sources(collection, name)
    importable(collection)
    module = imported_from(import_module(name), collection, name)
    validate(module, name)
    return cast(Cartridge, module)
