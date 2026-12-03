from pathlib import Path

from retrospeedlab.runner.lab.kept import kept_files, restore_broken
from retrospeedlab.runner.lab.session import PROMPT

HINTS = b'[{"state": "Boss", "presses": [[3, ["A"]]]}]'


def test_hints_and_knowledge_the_lab_broke_are_restored_and_good_ones_stay(tmp_path: Path) -> None:
    (tmp_path / "hints.json").write_bytes(b"[]")
    kept = kept_files(tmp_path)
    (tmp_path / "hints.json").write_bytes(HINTS)
    (tmp_path / "knowledge.yaml").write_text("mechanics: [", encoding="utf-8")

    restore_broken(tmp_path, kept)

    assert (tmp_path / "hints.json").read_bytes() == HINTS
    assert not (tmp_path / "knowledge.yaml").exists()


def test_broken_hints_go_back_to_the_ones_before(tmp_path: Path) -> None:
    (tmp_path / "hints.json").write_bytes(HINTS)
    kept = kept_files(tmp_path)
    (tmp_path / "hints.json").write_bytes(b'[{"state": 3}]')

    restore_broken(tmp_path, kept)

    assert (tmp_path / "hints.json").read_bytes() == HINTS


def test_the_prompt_names_everything_the_lab_needs() -> None:
    fields = ("title", "slug", "number", "reason", "minutes", "game_dir", "report", "checks", "verify", "facts")
    text = PROMPT.read_text(encoding="utf-8").format(**{field: f"<{field}>" for field in fields})
    assert all(f"<{field}>" in text for field in fields)
