import subprocess
from pathlib import Path

import pytest
import yaml
from pytest_bdd import given, scenarios, then, when
from repo_steward.config import Config, load_config

scenarios("features/steward.feature")

SUITE = Path(__file__).parents[2]
STEWARD_YAML = SUITE / "deploy" / "maintainer" / "steward.yaml"
VAULT = {
    "DISCORD_OWNER_ID": "800",
    "BUGSINK_API_BASE": "https://bugs.example.com/api/canonical/0",
    "BUGSINK_TEAM_ID": "team",
}
FRONT_MATTER = "---"
CONSOLE_URL = "https://steward.retrospeedlab.com"
CONSOLE_SETUP = SUITE / "deploy" / "maintainer" / "console-setup.sh"
CONSOLE_INCLUDE = SUITE / "deploy" / "maintainer" / "console" / "steward.conf"
TUNNEL = "127.0.0.1:{{TUNNEL_PORT}}"
DOKKU_HELPERS = SUITE / "deploy" / "dokku.sh"
TUNNEL_UNIT = SUITE / "deploy" / "maintainer" / "console" / "retro-speedlab-steward-tunnel.service"
TUNNEL_VALUES = ("KEYS=/keys", "TUNNEL_PORT=18195", "TUNNEL_USER=tunnel", "MAIN_ADDRESS=main.example.com")
PLACEHOLDER = "{{"
BRASS = "#e6b85c"
INK = "#120f12"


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


@then("its console is served at https://steward.retrospeedlab.com for the owner from the vault")
def console_for_the_owner(config: Config) -> None:
    assert (config.console.url, config.console.owner) == (CONSOLE_URL, VAULT["DISCORD_OWNER_ID"])


@then("the console wears brass on ink")
def brass_on_ink(config: Config) -> None:
    theme = config.console.theme
    assert theme is not None
    assert (theme.scheme, theme.accent, theme.background) == ("dark", BRASS, INK)


@given("Main's nginx include for steward.retrospeedlab.com", target_fixture="include")
def include() -> str:
    return CONSOLE_INCLUDE.read_text()


@then("it passes every request to the tunnel on Main's loopback with the event stream unbuffered")
def unbuffered(include: str) -> None:
    assert f"proxy_pass http://{TUNNEL};" in include
    assert "proxy_buffering off;" in include


@then("it asks for no owner gate, since the console signs the owner in itself")
def no_gate(include: str) -> None:
    assert "signed-in.conf" not in include
    assert "gate.conf" not in include


@then("the maintainer publishes its console only on the Home Lab's loopback at the tunnel's port")
def loopback_only() -> None:
    assert "--publish 127.0.0.1:${TUNNEL_PORT}:${CONSOLE_PORT}" in CONSOLE_SETUP.read_text()


@when("the setup renders the tunnel unit with the deploy template helper", target_fixture="unit")
def rendered_unit() -> str:
    script = 'source "$1"; shift; templated "$@"'
    command = ["bash", "-c", script, "bash", str(DOKKU_HELPERS), str(TUNNEL_UNIT), *TUNNEL_VALUES]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


@then("no placeholder is left, even where one appears twice on a line")
def every_placeholder_filled(unit: str) -> None:
    assert PLACEHOLDER not in unit
    assert "-R 127.0.0.1:18195:127.0.0.1:18195" in unit
