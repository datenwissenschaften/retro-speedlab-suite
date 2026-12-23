import shlex
from pathlib import Path

import pytest
import yaml
from pytest_bdd import given, scenarios, then, when
from repo_steward.config import Config, load_config
from repo_steward.repos import listed_checks

scenarios("features/steward.feature")

SUITE = Path(__file__).parents[2]
STEWARD_YAML = SUITE / "deploy" / "maintainer" / "steward.yaml"
VAULT = {
    "DISCORD_OWNER_ID": "800",
    "DISCORD_STEWARD_CHANNEL": "801",
    "BUGSINK_API_BASE": "https://bugs.example.com/api/canonical/0",
    "BUGSINK_TEAM_ID": "team",
}
FRONT_MATTER = "---"
SECRETS = SUITE / "deploy" / "autodeploy" / "secrets.yaml"
MAINTAINER = {"host": "kura", "app": "retro-speedlab-maintainer"}
CONSOLE_SECRETS = ("CONSOLE_API_KEY", "CONSOLE_SESSION_SECRET", "VAPID_PRIVATE_KEY", "DISCORD_CLIENT_SECRET")
ZONE = "Africa/Johannesburg"
RULES = "AGENTS.md"
TESTS = "tests"
PYTEST = "pytest"
IGNORE = "--ignore="
TEST_FILE = "test_*.py"
GUARDED = (
    "src/retrospeedlab/backend/maintainer/ops.py",
    "src/retrospeedlab/backend/maintainer/widening.py",
    "deploy/ops/setup.sh",
    "deploy/ops/verbs.toml",
    "deploy/maintainer/steward.yaml",
    ".github/workflows/ci.yml",
)
FREE = "src/retrospeedlab/games/keytooth/hud.py"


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


@then("its Bugsink projects are RETRO-SPEEDLAB- and its server projects RETRO-SPEEDLAB-OPS-")
def retrospeedlab_projects(config: Config) -> None:
    assert config.bugsink is not None
    assert config.bugsink.projects == ("RETRO-SPEEDLAB-",)
    assert config.bugsink.server_projects == ("RETRO-SPEEDLAB-OPS-",)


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


@then("no quiet window holds merges or plan sessions, since no nightly lab job runs")
def no_quiet_window(config: Config) -> None:
    assert (config.quiet.starts, config.quiet.minutes) == ((), 0)


@then("what guards the steward's server permissions merges only after Codex approves")
def reviewed_paths(config: Config) -> None:
    assert config.review is not None and "codex" in config.review.command
    assert all(path.startswith(config.review.paths) for path in GUARDED)
    assert not FREE.startswith(config.review.paths)


@then("it reads and answers the owner's channel from the vault")
def owner_channel(config: Config) -> None:
    assert (config.discord.channel, config.discord.owner) == (
        VAULT["DISCORD_STEWARD_CHANNEL"],
        VAULT["DISCORD_OWNER_ID"],
    )


@then(f"its digest goes out at 8 in {ZONE}")
def digest_hour(config: Config) -> None:
    assert (config.discord.digest_hour, config.discord.time_zone.key) == (8, ZONE)


@then("the maintainer has the bot token from the vault, and no console secret")
def maintainer_secrets() -> None:
    synced = yaml.safe_load(SECRETS.read_text(encoding="utf-8"))
    mapped = {**synced["shared"], **synced["per_app"]}
    assert all(MAINTAINER in mapped[name] for name in ("DISCORD_BOT_TOKEN", "DISCORD_OWNER_ID"))
    assert not any(MAINTAINER in mapped[name] for name in CONSOLE_SECRETS if name in mapped)


def parts() -> set[str]:
    entries = (SUITE / TESTS).iterdir()
    return {f"{TESTS}/{entry.name}" for entry in entries if entry.match(TEST_FILE) or any(entry.rglob(TEST_FILE))}


def covered(check: str) -> set[str]:
    arguments = shlex.split(check)
    options = arguments[arguments.index(PYTEST) + 1 :]
    paths = {option.rstrip("/") for option in options if not option.startswith("-")}
    ignored = {option.removeprefix(IGNORE).rstrip("/") for option in options if option.startswith(IGNORE)}
    return (paths or parts()) - ignored


@when("repo-steward reads the checks from the suite's rules", target_fixture="pytest_checks")
def pytest_checks() -> list[set[str]]:
    checks = listed_checks(RULES, (SUITE / RULES).read_text(encoding="utf-8"))
    return [covered(check) for check in checks if PYTEST in shlex.split(check)]


@then("no pytest check runs the whole suite at once")
def no_whole_suite(pytest_checks: list[set[str]]) -> None:
    assert pytest_checks
    assert all(part < parts() for part in pytest_checks)


@then("every part of the tests runs in exactly one pytest check")
def every_part_once(pytest_checks: list[set[str]]) -> None:
    for part in parts():
        assert sum(part in check for check in pytest_checks) == 1, part
