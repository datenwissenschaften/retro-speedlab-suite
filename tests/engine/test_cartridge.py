import sys
from pathlib import Path

import pytest

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import DEMO_COLLECTION, cartridge_name, listed, load_collection
from retrospeedlab.engine.sources import cartridge_files

CABINET = "cabinet"

GOOD = """
import math
import numpy as np
import pyxel

TITLE = "Good"
VERSION = "1.2.0"
RAM_SIZE = 2048
SPRITES = {"hero": (0, 8, 0, 8, 16)}


def reset(ram: bytearray, unlocked: bool) -> None:
    ram[0] = math.floor(np.float64(1.5))


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    ram[0] += buttons[7]


def draw(ram: bytes) -> None:
    pyxel.cls(ram[0])


def level(ram: bytes) -> int:
    return ram[0] // 4


def won(ram: bytes) -> bool:
    return ram[0] > 9


def endless(ram: bytes) -> bool:
    return False


def hero(ram: bytes) -> tuple[int, int, int] | None:
    return 0, ram[0], 0


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return False
"""


def collection_of(tmp_path: Path) -> Path:
    collection = tmp_path / CABINET
    collection.mkdir(exist_ok=True)
    (collection / "__init__.py").write_text("")
    return collection


def cartridge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, source: str) -> str:
    package = collection_of(tmp_path) / f"{name}_game"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "cartridge.py").write_text(source)
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    return f"{CABINET}.{name}_game.cartridge"


def test_a_cartridge_with_the_contract_loads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    assert load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "good", GOOD)).TITLE == "Good"


def test_a_cartridge_missing_a_function_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = GOOD.replace("def draw(ram: bytes) -> None:\n    pyxel.cls(ram[0])\n", "")
    with pytest.raises(ValueError, match="no draw function"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "drawless", source))


def test_a_cartridge_without_an_endless_mode_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = GOOD.replace("def endless(ram: bytes) -> bool:\n    return False\n", "")
    with pytest.raises(ValueError, match="no endless function"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "endless", source))


def test_a_cartridge_importing_more_than_its_allowed_modules_numpy_and_pyxel_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    for name, line in [
        ("logging", "import loguru"),
        ("system", "from os import path"),
        ("http", "import httpx"),
        ("paths", "import pathlib"),
        ("builtin", "import builtins"),
        ("stream", "from io import BytesIO"),
        ("interpreter", "import sys"),
    ]:
        with pytest.raises(ValueError, match="imports"):
            load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, name, f"{line}\n{GOOD}"))


def test_a_cartridge_that_opens_files_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = GOOD.replace("ram[0] = math.floor", "open('save.dat')\n    ram[0] = math.floor")
    with pytest.raises(ValueError, match="reaches"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "opener", source))


ENVIRON = "/proc/self/environ"
READING_ROUTES = {
    "open": f"open({ENVIRON!r}).read()",
    "getattr": f"getattr(np, 'fromfile')({ENVIRON!r})",
    "setattr": "setattr(np, 'pi', 3)",
    "import": f"__import__('os').open({ENVIRON!r}, 0)",
    "eval": f'eval("open({ENVIRON!r})")',
    "exec": f'exec("open({ENVIRON!r})")',
    "compile": "compile('1', 'x', 'eval')",
    "globals": f"globals()['open']({ENVIRON!r})",
    "vars": f"vars()['open']({ENVIRON!r})",
    "builtins": f"np.__builtins__['open']({ENVIRON!r})",
    "subclasses": "().__class__.__base__.__subclasses__()",
    "function_globals": "reset.__globals__",
    "numpy_fromfile": f"np.fromfile({ENVIRON!r}, dtype=np.uint8)",
    "numpy_load": f"np.load({ENVIRON!r})",
    "numpy_loadtxt": f"np.loadtxt({ENVIRON!r})",
    "numpy_genfromtxt": f"np.genfromtxt({ENVIRON!r})",
    "numpy_memmap": f"np.memmap({ENVIRON!r})",
    "numpy_save": "np.save('leak.npy', np.zeros(1))",
    "numpy_savez": "np.savez('leak.npz', np.zeros(1))",
    "numpy_tofile": "np.zeros(1).tofile('leak.bin')",
    "pyxel_load": f"pyxel.load({ENVIRON!r})",
    "pyxel_save": "pyxel.save('leak.pyxres')",
    "pyxel_image": f"pyxel.images[0].load(0, 0, {ENVIRON!r})",
    "pyxel_font": f"pyxel.Font({ENVIRON!r})",
    "pyxel_alias": f"engine = pyxel\n    engine.Font({ENVIRON!r})",
}
IMPORT_ROUTES = {
    "from_numpy": "from numpy import fromfile",
    "from_pyxel": "from pyxel import load",
    "pyxel_renamed": "import pyxel as engine",
    "from_dunder": "from math import __builtins__",
}


@pytest.mark.parametrize("route", sorted(READING_ROUTES))
def test_a_cartridge_reaching_files_or_hidden_objects_is_rejected(
    route: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    source = GOOD.replace("ram[0] = math.floor", f"{READING_ROUTES[route]}\n    ram[0] = math.floor")
    with pytest.raises(ValueError, match="a cartridge reaches no files"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, route, source))


@pytest.mark.parametrize("route", sorted(IMPORT_ROUTES))
def test_a_cartridge_importing_a_file_function_or_hidden_name_is_rejected(
    route: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    source = f"{IMPORT_ROUTES[route]}\n{GOOD}"
    with pytest.raises(ValueError, match="a cartridge reaches no files"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, route, source))


def test_a_cartridge_with_slots_and_a_frozen_dataclass_loads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    frozen = """
from dataclasses import dataclass


@dataclass(frozen=True)
class Course:
    rows: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "width", len(self.rows[0]))


class Cell:
    __slots__ = ("state",)
"""
    assert load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "frozen", GOOD + frozen)).TITLE


def test_a_cartridge_stepping_with_pyxel_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = GOOD.replace("ram[0] += buttons[7]", "ram[0] += pyxel.width")
    with pytest.raises(ValueError, match="headless"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "peeker", source))


def test_a_cartridge_brings_its_package_and_the_packages_above_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    name = cartridge(tmp_path, monkeypatch, "packaged", GOOD)
    (tmp_path / CABINET / "packaged_game" / "level.py").write_text("LEVEL = 1\n")
    assert sorted(cartridge_files(collection_of(tmp_path), name)) == [
        "cabinet/__init__.py",
        "cabinet/packaged_game/__init__.py",
        "cabinet/packaged_game/cartridge.py",
        "cabinet/packaged_game/level.py",
    ]
    assert sorted(cartridge_files(DEMO_COLLECTION, cartridge_name(DEMO_COLLECTION, "walk"))) == [
        "retrospeedlab/__init__.py",
        "retrospeedlab/engine/__init__.py",
        "retrospeedlab/engine/demo/__init__.py",
        "retrospeedlab/engine/demo/walk/__init__.py",
        "retrospeedlab/engine/demo/walk/cartridge.py",
    ]


def test_a_cartridge_without_a_semantic_version_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with pytest.raises(ValueError, match="semantic version"):
        load_cartridge(
            collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "unversioned", GOOD.replace('"1.2.0"', '"v1.2"'))
        )


def test_a_cartridge_with_a_sprite_that_is_no_image_box_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = GOOD.replace("(0, 8, 0, 8, 16)", "(0, 8, 0, 0, 16)")
    with pytest.raises(ValueError, match="SPRITES"):
        load_cartridge(collection_of(tmp_path), cartridge(tmp_path, monkeypatch, "flat", source))


def test_the_collection_lists_its_games_by_slug():
    collection = load_collection(DEMO_COLLECTION)
    assert (collection.title, listed(collection, "walk").number, listed(collection, "walk").version) == (
        "DEMO",
        1,
        "1.0.0",
    )
    with pytest.raises(LookupError):
        listed(collection, "run")


def shared(tmp_path: Path, source: str) -> None:
    folder = collection_of(tmp_path) / "shared"
    folder.mkdir()
    (folder / "__init__.py").write_text("")
    (folder / "font.py").write_text(source)


def test_a_cartridge_using_the_collection_shared_package_loads_with_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    shared(tmp_path, "import pyxel\nimport cabinet.shared\n\nGLYPH = 3\n")
    name = cartridge(tmp_path, monkeypatch, "lettered", f"from cabinet.shared.font import GLYPH\n{GOOD}")
    assert load_cartridge(collection_of(tmp_path), name).TITLE == "Good"
    assert {"cabinet/shared/__init__.py", "cabinet/shared/font.py"} <= set(
        cartridge_files(collection_of(tmp_path), name)
    )


def test_a_shared_package_importing_a_forbidden_module_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    shared(tmp_path, "import subprocess\n")
    with pytest.raises(ValueError, match="cabinet/shared/font.py imports"):
        load_cartridge(
            collection_of(tmp_path),
            cartridge(tmp_path, monkeypatch, "spawning", f"from cabinet.shared.font import GLYPH\n{GOOD}"),
        )
