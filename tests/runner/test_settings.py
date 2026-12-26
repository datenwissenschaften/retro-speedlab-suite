from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from retrospeedlab.engine.video import Encoder
from retrospeedlab.runner.settings import CONFIG, KAFKA_BOOTSTRAP, TEMPO_OTLP, load_settings
from tests.runner.conftest import KAFKA, TEMPO


def shipped() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def written(folder: Path, document: dict[str, Any]) -> Path:
    path = folder / "config.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def test_the_shipped_config_embeds_the_typed_search_settings() -> None:
    settings = load_settings(CONFIG)

    assert settings.collection == (CONFIG.parent / "../games").resolve()
    assert settings.search.video.encoder is Encoder.NVENC
    assert settings.search.speedrun.polishers == 2


def test_the_runner_reaches_kafka_and_tempo_at_the_addresses_its_environment_names() -> None:
    settings = load_settings(CONFIG)

    assert (settings.search.events.kafka, settings.search.agent.traces) == (KAFKA, TEMPO)


@pytest.mark.parametrize("name", [KAFKA_BOOTSTRAP, TEMPO_OTLP])
def test_a_missing_address_stops_the_runner(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.delenv(name)

    with pytest.raises(RuntimeError, match=f"Set {name}"):
        load_settings(CONFIG)


@pytest.mark.parametrize("key", ["scouts", "segment_seconds"])
def test_a_missing_search_key_is_named(tmp_path: Path, key: str) -> None:
    document = shipped()
    del document["search"]["speedrun"][key]

    with pytest.raises(ValidationError, match=f"search.speedrun.{key}\n  Field required"):
        load_settings(written(tmp_path, document))


@pytest.mark.parametrize(("section", "key"), [("search", "log_level"), ("search", "upload"), ("lab", "hours")])
def test_an_unknown_key_is_named(tmp_path: Path, section: str, key: str) -> None:
    document = shipped()
    document[section][key] = "INFO"

    with pytest.raises(ValidationError, match=f"{section}.{key}\n  Extra inputs are not permitted"):
        load_settings(written(tmp_path, document))


@pytest.mark.parametrize(
    ("path", "value"),
    [(("slots",), "3"), (("bandit", "enabled"), "yes"), (("search", "ui", "release"), 24), (("lab", "checks"), "ruff")],
)
def test_a_value_of_the_wrong_type_is_named(tmp_path: Path, path: tuple[str, ...], value: object) -> None:
    document = shipped()
    section = document
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value

    with pytest.raises(ValidationError, match=f"{'.'.join(path)}\n"):
        load_settings(written(tmp_path, document))
