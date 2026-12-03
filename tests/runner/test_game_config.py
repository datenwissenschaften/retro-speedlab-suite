from pathlib import Path

import pytest
import yaml

import retrospeedlab.engine
from retrospeedlab.runner.allocation import static_workers
from retrospeedlab.runner.game_config import GAME_CONFIG, Slot, write_game_config
from retrospeedlab.runner.settings import CONFIG, load_settings
from retrospeedlab.search.settings import SearchTurn, load_config
from retrospeedlab.search.speedrun.hints import hints_path, load_hints
from retrospeedlab.search.ui.relay import UPLOAD_KEY

DEMO = Path(retrospeedlab.engine.__file__).parent / "demo"
BACKGROUND = Slot(featured=False, policy=False)


def runner_config(folder: Path) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document["collection"], document["working"] = str(DEMO), str(folder / "working")
    path = folder / "config.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def written(folder: Path, slot: Slot) -> Path:
    settings = load_settings(runner_config(folder))
    return write_game_config(settings, "walk", slot, static_workers(settings.search.speedrun), None, GAME_CONFIG)


def test_every_game_gets_a_core_config_of_its_own(tmp_path: Path) -> None:
    config = load_config(written(tmp_path, BACKGROUND))
    assert config.training.game == "walk"
    assert config.paths.collection == DEMO.resolve()
    assert config.paths.cache == tmp_path / "working" / "walk" / "cache"


def test_a_game_config_holds_no_upload_key_the_lab_could_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(UPLOAD_KEY, "secret-upload-key")

    written_text = written(tmp_path, BACKGROUND).read_text(encoding="utf-8")

    assert "secret-upload-key" not in written_text
    assert "api_key" not in written_text


def test_only_the_owner_reads_a_game_config(tmp_path: Path) -> None:
    assert written(tmp_path, BACKGROUND).stat().st_mode & 0o777 == 0o600


def test_a_new_game_starts_without_lab_hints(tmp_path: Path) -> None:
    assert load_hints(hints_path(written(tmp_path, BACKGROUND))) == []


def test_only_the_featured_slot_streams_and_only_policy_slots_train_the_policy(tmp_path: Path) -> None:
    featured = load_config(written(tmp_path, Slot(featured=True, policy=True)))
    background = load_config(written(tmp_path, BACKGROUND))
    assert (featured.ui.live, featured.speedrun.policy) == (True, True)
    assert (background.ui.live, background.speedrun.policy) == (False, False)


def test_a_game_searches_with_the_workers_it_is_given(tmp_path: Path) -> None:
    settings = load_settings(runner_config(tmp_path))
    workers = {"scouts": 4, "backtrackers": 1, "beam_scouts": 1, "vision_scouts": 0, "polishers": 2}
    turn = SearchTurn(index=4801, arm="bandit")
    config = load_config(write_game_config(settings, "walk", BACKGROUND, workers, turn, GAME_CONFIG))
    speedrun = config.speedrun
    assert (speedrun.scouts, speedrun.backtrackers, speedrun.beam_scouts, speedrun.polishers) == (4, 1, 1, 2)
    assert speedrun.turn == turn
    assert load_config(written(tmp_path, BACKGROUND)).speedrun.turn is None
