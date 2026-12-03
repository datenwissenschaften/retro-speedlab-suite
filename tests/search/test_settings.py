from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.video import Encoder
from retrospeedlab.search.settings import GameSettings, SearchTurn, load_config


def _document() -> dict[str, Any]:
    return {
        "paths": {
            "collection": str(DEMO_COLLECTION),
            "models": "models",
            "cache": "cache",
            "lab_run": "lab-run",
        },
        "training": {"game": "walk"},
        "ui": {"enable": True, "live": True, "release": "local"},
        "agent": {"traces": "http://traces.test:4318"},
        "events": {"kafka": None},
        "video": {"encoder": "h264_nvenc", "max_encoders": 3},
        "speedrun": {
            "scouts": 3,
            "backtrackers": 2,
            "beam_scouts": 2,
            "vision_scouts": 1,
            "polishers": 2,
            "segment_seconds": 60,
            "policy": False,
            "policy_emulators": 3,
            "turn": {"index": 4801, "arm": "bandit"},
        },
    }


def _write(tmp_path: Path, document: dict[str, Any]) -> Path:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return config_path


def test_complete_config_loads(tmp_path: Path) -> None:
    config = load_config(_write(tmp_path, _document()))

    cartridge = "retrospeedlab.engine.demo.walk.cartridge"
    assert config.game == GameSettings("walk", 1, "Walk", "1.0.0", "DEMO", cartridge)
    assert (config.speedrun.scouts, config.speedrun.segment_seconds) == (3, 60.0)
    assert config.speedrun.turn == SearchTurn(index=4801, arm="bandit")
    assert config.video.encoder is Encoder.NVENC
    assert config.agent.traces == "http://traces.test:4318"


def test_paths_resolve_relative_to_the_config_file(tmp_path: Path) -> None:
    config = load_config(_write(tmp_path, _document()))

    assert config.paths.collection == DEMO_COLLECTION.resolve()
    assert config.paths.models == (tmp_path / "models").resolve()
    assert config.paths.cache == (tmp_path / "cache").resolve()
    assert config.paths.lab_run == (tmp_path / "lab-run").resolve()


def test_missing_config_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.yaml")


def test_the_game_must_be_listed_in_the_collection(tmp_path: Path) -> None:
    document = _document()
    document["training"]["game"] = "comet_courier"

    with pytest.raises(LookupError, match="DEMO lists 0 games named comet_courier"):
        load_config(_write(tmp_path, document))


@pytest.mark.parametrize(("section", "key"), [("speedrun", "polishers"), ("ui", "live"), ("events", "kafka")])
def test_a_missing_key_is_named_when_the_config_loads(tmp_path: Path, section: str, key: str) -> None:
    document = _document()
    del document[section][key]

    with pytest.raises(ValidationError, match=f"{section}.{key}\n  Field required"):
        load_config(_write(tmp_path, document))


def test_a_missing_section_is_named_when_the_config_loads(tmp_path: Path) -> None:
    document = _document()
    del document["speedrun"]

    with pytest.raises(ValidationError, match="speedrun\n  Field required"):
        load_config(_write(tmp_path, document))


@pytest.mark.parametrize(
    ("section", "key"),
    [("speedrun", "category"), ("ui", "twitch"), ("speedrun", "guide")],
)
def test_an_unknown_key_is_named_when_the_config_loads(tmp_path: Path, section: str, key: str) -> None:
    document = _document()
    document[section][key] = "Any%"

    with pytest.raises(ValidationError, match=f"{section}.{key}\n  Extra inputs are not permitted"):
        load_config(_write(tmp_path, document))


@pytest.mark.parametrize("section", ["upload", "twitch", "log_level"])
def test_an_unknown_section_is_named_when_the_config_loads(tmp_path: Path, section: str) -> None:
    with pytest.raises(ValidationError, match=f"{section}\n  Extra inputs are not permitted"):
        load_config(_write(tmp_path, _document() | {section: "INFO"}))


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("speedrun", "policy", "no"),
        ("speedrun", "scouts", 0),
        ("speedrun", "scouts", "3"),
        ("speedrun", "scouts", True),
        ("speedrun", "backtrackers", -1),
        ("speedrun", "segment_seconds", 0),
        ("ui", "enable", "yes"),
        ("ui", "release", " "),
        ("video", "encoder", "libx265"),
        ("video", "max_encoders", 0),
    ],
)
def test_a_malformed_value_is_named_when_the_config_loads(
    tmp_path: Path, section: str, key: str, value: object
) -> None:
    document = _document()
    document[section][key] = value

    with pytest.raises(ValidationError, match=f"{section}.{key}\n"):
        load_config(_write(tmp_path, document))
