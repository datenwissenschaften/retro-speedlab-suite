from pathlib import Path

import pytest
from pydantic import ValidationError

from retrospeedlab.lake.settings import load_settings

CONFIG = Path(__file__).parents[2] / "src" / "retrospeedlab" / "lake" / "config.yaml"
SECRETS = (
    "BUGSINK_API_BASE",
    "BUGSINK_API_TOKEN",
    "DISCORD_BOT_TOKEN",
    "DISCORD_RECORDS_CHANNEL",
    "EXPERIMENTS_DATABASE_PASSWORD",
    "GITHUB_TOKEN",
    "LAKE_ACCESS_KEY_ID",
    "LAKE_SECRET_ACCESS_KEY",
    "STREAM_ELEMENTS_JWT",
    "TWITCH_CLIENT_ID",
    "TWITCH_CLIENT_SECRET",
    "UMAMI_API_BASE",
    "UMAMI_PASSWORD",
    "UMAMI_USERNAME",
    "UMAMI_WEBSITE_ID",
    "UPLOAD_API_KEY",
    "UPTIME_URL",
    "YOUTUBE_CLIENT_ID",
    "YOUTUBE_CLIENT_SECRET",
    "YOUTUBE_REFRESH_TOKEN",
)


def test_the_shipped_configuration_loads_with_its_secrets_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in SECRETS:
        monkeypatch.setenv(name, f"{name.lower()}-value")

    settings = load_settings(CONFIG)

    assert settings.sources.uptime.url == "uptime_url-value"
    assert settings.sources.github.token == "github_token-value"


def test_a_missing_secret_stops_the_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in SECRETS:
        monkeypatch.setenv(name, "value")
    monkeypatch.delenv("UPTIME_URL")

    with pytest.raises(RuntimeError, match="Set UPTIME_URL"):
        load_settings(CONFIG)


def test_a_quoted_number_in_the_configuration_is_rejected(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in SECRETS:
        monkeypatch.setenv(name, "value")
    config = tmp_path / "config.yaml"
    config.write_text(CONFIG.read_text(encoding="utf-8").replace("retention_hours: 168", 'retention_hours: "168"'))

    with pytest.raises(ValidationError, match="retention_hours"):
        load_settings(config)
