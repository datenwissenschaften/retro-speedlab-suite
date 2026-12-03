import os
from pathlib import Path

import pytest

from retrospeedlab.engine.atomic import OWNER_ONLY, atomic_write

PERMISSIONS = 0o777


def test_a_save_is_written_beside_the_old_one_and_renamed_over_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "unlocked.json"
    path.write_bytes(b"old")
    seen: list[tuple[str, bytes, bytes]] = []
    rename = Path.replace

    def replace(self: Path, target: Path) -> Path:
        seen.append((self.name, self.read_bytes(), path.read_bytes()))
        return rename(self, target)

    monkeypatch.setattr(Path, "replace", replace)
    atomic_write(path, b"new", OWNER_ONLY)

    assert seen == [(f".unlocked.json.{os.getpid()}.tmp", b"new", b"old")]
    assert (path.read_bytes(), list(tmp_path.iterdir())) == (b"new", [path])


def test_a_save_that_fails_before_the_rename_leaves_the_old_file_whole(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "ghosts.json"
    path.write_bytes(b"old")

    def crash(self: Path, target: Path) -> Path:
        raise OSError("power cut")

    monkeypatch.setattr(Path, "replace", crash)
    with pytest.raises(OSError, match="power cut"):
        atomic_write(path, b"new", OWNER_ONLY)

    assert path.read_bytes() == b"old"


def test_an_owner_only_file_is_owner_only_before_it_is_renamed_into_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    modes: list[int] = []
    rename = Path.replace

    def replace(self: Path, target: Path) -> Path:
        modes.append(self.stat().st_mode & PERMISSIONS)
        return rename(self, target)

    monkeypatch.setattr(Path, "replace", replace)
    atomic_write(tmp_path / "config.yaml", b"secret", OWNER_ONLY)

    assert modes == [OWNER_ONLY]
    assert (tmp_path / "config.yaml").stat().st_mode & PERMISSIONS == OWNER_ONLY
