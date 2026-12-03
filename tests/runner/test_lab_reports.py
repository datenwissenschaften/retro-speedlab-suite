from pathlib import Path

import pytest

from retrospeedlab.runner.lab import run
from retrospeedlab.runner.lab.run import publish_every_report


def test_a_lab_run_publishes_the_waiting_reports_of_every_game_with_a_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for slug in ["a", "c", "gone"]:
        (tmp_path / slug).mkdir()
        (tmp_path / slug / "config.yaml").write_text(slug, encoding="utf-8")
    published: list[tuple[str, Path]] = []

    def load_config(config: Path) -> str:
        return config.read_text(encoding="utf-8")

    def publish_reports(settings: str, project: Path) -> None:
        published.append((settings, project))

    monkeypatch.setattr(run, "load_config", load_config)
    monkeypatch.setattr(run, "publish_reports", publish_reports)

    publish_every_report(tmp_path, ["a", "b", "c"])

    assert published == [("a", tmp_path / "a"), ("c", tmp_path / "c")]
