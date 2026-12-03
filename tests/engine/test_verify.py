import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.movie import encode
from retrospeedlab.engine.pad import packed, unpacked
from retrospeedlab.engine.verify import MAX_FRAMES, verified
from retrospeedlab.engine.web import build_web
from tests.engine.test_console import DEMO, LEFT, RIGHT

TO_THE_GOAL = 184


def inputs(pressed: list[np.ndarray]) -> bytes:
    return bytes(packed(tuple(bool(button) for button in buttons)) for buttons in pressed)


def test_a_packed_frame_is_the_movie_byte_and_unpacks_to_its_buttons():
    pressed = [RIGHT, LEFT, RIGHT + LEFT, np.zeros_like(RIGHT)]
    assert inputs(pressed) == encode(np.array(pressed))
    assert [unpacked(frame) for frame in inputs(pressed)] == [tuple(bool(b) for b in buttons) for buttons in pressed]


def test_the_replay_names_the_frame_the_run_is_won_on():
    run = verified(DEMO_COLLECTION, DEMO, inputs([np.zeros_like(RIGHT)] * 3 + [RIGHT] * (TO_THE_GOAL + 10)))
    assert run == {"cartridge": DEMO, "version": "1.0.0", "won_at": 3 + TO_THE_GOAL}
    assert verified(DEMO_COLLECTION, DEMO, inputs([RIGHT] * (TO_THE_GOAL - 1)))["won_at"] is None


def test_a_run_longer_than_thirty_minutes_is_rejected_before_it_replays():
    assert MAX_FRAMES == 30 * 60 * 60
    with pytest.raises(ValueError, match="longer than"):
        verified(DEMO_COLLECTION, DEMO, bytes(MAX_FRAMES + 1))


def test_the_browser_app_verifies_a_run_on_its_own(tmp_path: Path):
    build_web(DEMO_COLLECTION, DEMO, tmp_path / "web", "../pyxel/pyxel.js")
    manifest = json.loads((tmp_path / "web" / "manifest.json").read_text())
    with zipfile.ZipFile(tmp_path / "web" / manifest["app"]) as app:
        app.extractall(tmp_path / "app")
    command = [sys.executable, "-E", "-s", "-m", manifest["verifier"], manifest["cartridge"]]
    replay = subprocess.run(
        command, cwd=tmp_path / "app" / "game", input=inputs([RIGHT] * TO_THE_GOAL), capture_output=True, check=True
    )
    assert json.loads(replay.stdout)["won_at"] == TO_THE_GOAL
