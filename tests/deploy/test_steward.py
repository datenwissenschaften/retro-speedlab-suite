from pathlib import Path

import pytest
import yaml
from pytest_bdd import given, scenarios, then, when
from repo_steward.config import Config, load_config

scenarios("features/steward.feature")

SUITE = Path(__file__).parents[2]
STEWARD_YAML = SUITE / "deploy" / "maintainer" / "steward.yaml"
VAULT = {
    "DISCORD_MAINTAINER_CHANNEL": "700",
    "DISCORD_OWNER_ID": "800",
    "BUGSINK_API_BASE": "https://bugs.example.com/api/canonical/0",
    "BUGSINK_TEAM_ID": "team",
}
FRONT_MATTER = "---"


@given("the vault fills the maintainer's environment")
def vault(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in VAULT.items():
        monkeypatch.setenv(name, value)


@when("repo-steward loads deploy/maintainer/steward.yaml", target_fixture="config")
def config() -> Config:
    return load_config(STEWARD_YAML)


@then("it maintains retro-speedlab-suite")
def maintains_the_suite(config: Config) -> None:
    assert config.repository.name.endswith("/retro-speedlab-suite")


@then("its brief, rules, skills and ops verb table are in the suite")
def files_in_the_suite(config: Config) -> None:
    assert config.repository.skills is not None and config.ops is not None
    named = (config.repository.brief, config.repository.rules, config.repository.skills, config.ops.table)
    assert all((SUITE / path).exists() for path in named)


@then("every product skill has a name that matches its folder")
def skills_named(config: Config) -> None:
    assert config.repository.skills is not None
    folders = [folder for folder in (SUITE / config.repository.skills).iterdir() if folder.is_dir()]
    assert folders
    for folder in folders:
        front_matter = (folder / "SKILL.md").read_text(encoding="utf-8").split(FRONT_MATTER)[1]
        assert yaml.safe_load(front_matter)["name"] == folder.name
