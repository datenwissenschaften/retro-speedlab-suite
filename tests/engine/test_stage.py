import subprocess
import sys
from pathlib import Path

import pytest

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.sources import cartridge_files

REPOSITORY = Path(__file__).parents[2]
STARTS_PYXEL = """
from pathlib import Path
from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import DEMO_COLLECTION, cartridge_name
from retrospeedlab.engine.stage import start_pyxel

start_pyxel(load_cartridge(DEMO_COLLECTION, cartridge_name(DEMO_COLLECTION, "walk")), True)
print(Path("hints.json").resolve().parent)
"""


def test_a_relative_path_still_names_the_same_file_after_the_engine_starts_pyxel(tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-c", STARTS_PYXEL], cwd=tmp_path, capture_output=True, text=True, check=True
    )

    assert done.stdout.strip() == str(tmp_path)


def test_a_relative_collection_brings_the_same_cartridge_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(REPOSITORY)
    relative = GAMES_COLLECTION.relative_to(REPOSITORY)
    name = cartridge_name(GAMES_COLLECTION, "comet_courier")

    assert cartridge_files(relative, name) == cartridge_files(GAMES_COLLECTION, name)
