import threading
from dataclasses import dataclass
from pathlib import Path

import pytest
from loguru import logger

from retrospeedlab.search.settings import LiveUISettings, SearchConfig, load_config
from retrospeedlab.search.speedrun import levels as levels_module
from retrospeedlab.search.ui.relay import API_URL, UPLOAD_KEY
from retrospeedlab.search.workflow import speedrun as speedrun_module
from tests.search.fakes import FakeWrapper, write_config


@dataclass(slots=True)
class RecordedRelay:
    url: str
    started: list[str]

    def start(self) -> None:
        self.started.append(self.url)


def test_the_stream_relay_runs_only_with_the_ui_and_needs_a_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started: list[str] = []

    def relay(url: str, key: str, ui: LiveUISettings, live: Path, game: str) -> RecordedRelay:
        return RecordedRelay(url, started)

    monkeypatch.setattr(speedrun_module, "LiveRelay", relay)
    settings = load_config(write_config(tmp_path))
    with_ui = settings.model_copy(update={"ui": settings.ui.model_copy(update={"enable": True})})

    speedrun_module.start_relay(settings)
    with pytest.raises(RuntimeError):
        speedrun_module.start_relay(with_ui)
    monkeypatch.setenv(UPLOAD_KEY, "key")
    speedrun_module.start_relay(with_ui)

    assert started == [API_URL]


def test_the_lab_status_is_published_until_stopped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    published: list[Path] = []
    stopped = threading.Event()

    def publish(marker: Path) -> None:
        published.append(marker)
        stopped.set()

    monkeypatch.setattr(speedrun_module, "publish_lab_run", publish)
    monkeypatch.setattr(speedrun_module, "LAB_POLL_SECONDS", 0.0)

    speedrun_module.watch_lab(tmp_path / ".lab-run", stopped)

    assert published == [tmp_path / ".lab-run"]


def test_the_speedrun_relays_watches_the_lab_and_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def start_relay(settings: SearchConfig) -> None:
        calls.append("relay")

    def speedrun_forever(wrapper: str, config: Path) -> None:
        calls.append("run")

    monkeypatch.setattr(speedrun_module, "start_relay", start_relay)
    monkeypatch.setattr(speedrun_module, "speedrun_forever", speedrun_forever)

    speedrun_module.speedrun(FakeWrapper, write_config(tmp_path))

    assert calls == ["relay", "run"]


def test_a_search_that_raises_logs_its_traceback_before_it_stops(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(wrapper: str, config: Path) -> None:
        raise IndexError("room 5")

    def retire_other_major(settings: SearchConfig, game_dir: Path) -> None:
        return None

    monkeypatch.setattr(levels_module, "retire_other_major", retire_other_major)
    monkeypatch.setattr(levels_module, "search_forever", broken)
    messages: list[str] = []
    sink = logger.add(messages.append, format="{message}")
    with pytest.raises(IndexError):
        levels_module.speedrun_forever(FakeWrapper, write_config(tmp_path))
    logger.remove(sink)

    assert "The search raised and stops" in messages[0] and "IndexError: room 5" in messages[0]
