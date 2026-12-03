from pathlib import Path

import msgspec
import pytest

from retrospeedlab.engine.unlocks import UnlockFile


def test_a_game_stays_unlocked_in_the_save_file_under_its_slug(tmp_path: Path):
    save = UnlockFile(tmp_path / "save" / "unlocked.json")
    assert not save.unlocked("walk")
    save.unlock("walk")
    save.unlock("run")
    save.unlock("walk")
    reopened = UnlockFile(tmp_path / "save" / "unlocked.json")
    assert reopened.unlocked("walk") and reopened.slugs() == {"walk", "run"}
    assert msgspec.json.decode((tmp_path / "save" / "unlocked.json").read_bytes()) == ["run", "walk"]


def test_a_save_file_of_another_shape_is_rejected(tmp_path: Path):
    (tmp_path / "unlocked.json").write_text('{"walk": true}')
    with pytest.raises(msgspec.ValidationError, match="Expected `array`"):
        UnlockFile(tmp_path / "unlocked.json").unlocked("walk")
