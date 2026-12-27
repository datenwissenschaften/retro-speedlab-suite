import base64
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from subprocess import CompletedProcess

import pytest

from deploy.autodeploy import secrets
from deploy.autodeploy.secrets import BUSY, DOKKU_SSH, SECRETS_FILE, Dokku, Secrets, SyncError, Target

MADO = "dokku@mado.example"
KURA = "kura-dokku"
KAMADO = "kamado-dokku"
LABELS = {MADO: "mado", KURA: "kura", KAMADO: "kamado"}
NEW_TOKEN = "new-discord-token-7f3a"
GITHUB_TOKEN = "github-token-91c2"
UPLOAD_KEY = "upload-key-55d0"
SERVER = "https://vault.example"
BACKEND = Target("mado", "retro-speedlab-backend")
RUNNER = Target("kamado", "retro-speedlab-runner")
HOSTS_APP = Target("mado", "retro-speedlab-hosts")
GRAFANA = Target("kura", "retro-speedlab-grafana")
SECRETS_YAML = """
shared:
  DISCORD_BOT_TOKEN:
    - {host: mado, app: retro-speedlab-backend}
    - {host: kamado, app: retro-speedlab-runner}
  UPLOAD_API_KEY:
    - {host: mado, app: retro-speedlab-hosts}
per_app:
  GITHUB_TOKEN:
    - {host: mado, app: retro-speedlab-backend}
unsynced: [POSTGRES_PASSWORD]
"""
CREDENTIALS = f"BW_SERVER={SERVER}\nBW_CLIENTID=user.id\nBW_CLIENTSECRET=client-secret-3e1\nBW_PASSWORD=master-8b4\n"


@dataclass(slots=True)
class Servers:
    config: dict[Target, dict[str, str]]
    vault: dict[str, str]
    busy: set[str]
    commands: list[list[str]]
    stdins: list[str]
    off: set[str]

    def run(self, command: list[str], stdin: str, environment: dict[str, str]) -> CompletedProcess[str]:
        self.commands.append(command)
        self.stdins.append(stdin)
        if command[0] == "ssh" and command[len(DOKKU_SSH)] in self.off:
            return CompletedProcess(command, 255, "", "")
        if command[0] == "ssh":
            return CompletedProcess(command, 0, self.dokku(command[len(DOKKU_SSH)], command[len(DOKKU_SSH) + 1 :]), "")
        if command[0] == "bash":
            return CompletedProcess(command, BUSY if command[-1] in self.busy else 0, "", "")
        return CompletedProcess(command, 0, self.bw(command[1:], stdin), "")

    def dokku(self, host: str, arguments: list[str]) -> str:
        label = LABELS[host]
        if arguments[0] == "apps:list":
            return "=====> My Apps\n" + "\n".join(one.app for one in self.config if one.host == label)
        if arguments[0] == "config:keys":
            return "\n".join(self.config[Target(label, arguments[1])])
        if arguments[0] == "config:export":
            return json.dumps(self.config[Target(label, arguments[-1])])
        for pair in arguments[4:]:
            key, _, value = pair.partition("=")
            self.config[Target(label, arguments[3])][key] = base64.b64decode(value).decode()
        return ""

    def bw(self, arguments: list[str], stdin: str) -> str:
        if arguments[0] == "status":
            return json.dumps({"serverUrl": SERVER, "status": "locked"})
        if arguments[0] == "unlock":
            return "session-key"
        if arguments[0] == "create":
            item = json.loads(base64.b64decode(stdin))
            self.vault[item["name"]] = item["login"]["password"]
            return ""
        if arguments[0] != "list":
            return ""
        if arguments[1] == "organizations":
            return json.dumps([{"id": "org", "name": "RetroSpeedLab"}])
        if arguments[1] == "collections":
            return json.dumps([{"id": "collection", "name": "Default collection"}])
        return json.dumps(
            [{"name": name, "type": 1, "login": {"password": value}} for name, value in self.vault.items()]
        )

    def calls(self, verb: str) -> list[list[str]]:
        return [command for command in self.commands if verb in " ".join(command)]


@pytest.fixture
def loaded(tmp_path: Path) -> Secrets:
    path = tmp_path / "secrets.yaml"
    path.write_text(SECRETS_YAML, encoding="utf-8")
    return secrets.load_secrets(path)


@pytest.fixture
def servers(monkeypatch: pytest.MonkeyPatch) -> Servers:
    found = Servers(
        config={
            BACKEND: {"DISCORD_BOT_TOKEN": "old", "GITHUB_TOKEN": GITHUB_TOKEN, "DATABASE_URL": "postgres://x"},
            RUNNER: {"DISCORD_BOT_TOKEN": "old"},
            HOSTS_APP: {"UPLOAD_API_KEY": UPLOAD_KEY},
            GRAFANA: {"POSTGRES_PASSWORD": "p", "NEW_API_TOKEN": "t"},
        },
        vault={
            "DISCORD_BOT_TOKEN": NEW_TOKEN,
            "UPLOAD_API_KEY": UPLOAD_KEY,
            "GITHUB_TOKEN@retro-speedlab-backend": GITHUB_TOKEN,
            "RESTIC_BACKUP": "restic-2c9",
        },
        busy=set(),
        commands=[],
        stdins=[],
        off=set(),
    )
    monkeypatch.setattr(secrets, "run", found.run)
    return found


@pytest.fixture
def credentials(tmp_path: Path) -> Path:
    path = tmp_path / "sync.env"
    path.write_text(CREDENTIALS, encoding="utf-8")
    path.chmod(0o600)
    return path


def echoing_failure(command: list[str], stdin: str, environment: dict[str, str]) -> CompletedProcess[str]:
    return CompletedProcess(command, 1, NEW_TOKEN, NEW_TOKEN)


def dokku() -> Dokku:
    return Dokku({"mado": MADO, "kura": KURA, "kamado": KAMADO})


def test_the_repository_secrets_yaml_is_valid() -> None:
    found = secrets.load_secrets(SECRETS_FILE)
    assert "GITHUB_TOKEN@retro-speedlab-lakehouse" in found.items()
    assert "RESTREAM_REFRESH_TOKEN" in found.unsynced


@pytest.mark.parametrize(
    "document",
    [
        "shared: {}\nper_app: {}\n",
        "shared: {}\nper_app: {}\nunsynced: []\nextra: {}\n",
        "shared:\n  TOKEN:\n    - {host: laptop, app: retro-speedlab-backend}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN:\n    - {host: home-lab, app: retro-speedlab-backend}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN:\n    - {host: mado, app: other-app}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN:\n    - {host: mado, app: retro-speedlab-backend, key: X}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN: []\nper_app: {}\nunsynced: []\n",
        "shared:\n  token:\n    - {host: mado, app: retro-speedlab-backend}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN:\n    - {host: mado, app: retro-speedlab-backend}\n"
        "    - {host: mado, app: retro-speedlab-backend}\nper_app: {}\nunsynced: []\n",
        "shared:\n  TOKEN:\n    - {host: mado, app: retro-speedlab-backend}\nper_app: {}\nunsynced: [TOKEN]\n",
        "shared: {}\nper_app:\n  TOKEN:\n    - {host: mado, app: retro-speedlab-hosts}\n"
        "    - {host: kura, app: retro-speedlab-hosts}\nunsynced: []\n",
    ],
)
def test_an_invalid_secrets_yaml_is_refused(tmp_path: Path, document: str) -> None:
    path = tmp_path / "secrets.yaml"
    path.write_text(document, encoding="utf-8")
    with pytest.raises(ValueError):
        secrets.load_secrets(path)


def test_changed_secrets_are_set_and_restarted_by_kind_and_a_busy_app_stays_pending(
    loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    pending = tmp_path / "pending"
    servers.busy = {RUNNER.app}
    secrets.sync(loaded, dokku(), credentials, pending, False)
    encoded = base64.b64encode(NEW_TOKEN.encode()).decode()
    assert [command[len(DOKKU_SSH) :] for command in servers.calls("config:set")] == [
        [KAMADO, "config:set", "--no-restart", "--encoded", RUNNER.app, f"DISCORD_BOT_TOKEN={encoded}"],
        [MADO, "config:set", "--no-restart", "--encoded", BACKEND.app, f"DISCORD_BOT_TOKEN={encoded}"],
    ]
    restarts = [command for command in servers.commands if command[0] == "bash"]
    assert [command[-1] for command in restarts] == [RUNNER.app, BACKEND.app]
    assert "LAB_MARKERS" in restarts[0][2] and "ps:restart" in restarts[0][2] and "ps:rebuild" in restarts[1][2]
    assert json.loads(pending.read_text(encoding="utf-8")) == [["kamado", RUNNER.app]]
    assert "NEW_API_TOKEN on kura/retro-speedlab-grafana" in caplog.text
    assert "POSTGRES_PASSWORD" not in caplog.text
    servers.busy = set()
    servers.commands.clear()
    secrets.sync(loaded, dokku(), credentials, pending, False)
    assert servers.calls("config:set") == []
    assert [command[-1] for command in servers.commands if command[0] == "bash"] == [RUNNER.app]
    assert json.loads(pending.read_text(encoding="utf-8")) == []


def test_a_switched_off_kamado_waits_for_its_secrets_and_its_restart_while_the_others_sync(
    loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO")
    pending = tmp_path / "pending"
    pending.write_text(json.dumps([["kamado", RUNNER.app]]), encoding="utf-8")
    servers.off = {KAMADO}
    secrets.sync(loaded, dokku(), credentials, pending, False)
    assert [command[len(DOKKU_SSH)] for command in servers.calls("config:set")] == [MADO]
    assert [command[-1] for command in servers.commands if command[0] == "bash"] == [BACKEND.app]
    assert json.loads(pending.read_text(encoding="utf-8")) == [["kamado", RUNNER.app]]
    assert "kamado does not answer, its secrets wait until it does" in caplog.text
    servers.off = set()
    servers.commands.clear()
    secrets.sync(loaded, dokku(), credentials, pending, False)
    assert [command[len(DOKKU_SSH)] for command in servers.calls("config:set")] == [KAMADO]
    assert [command[-1] for command in servers.commands if command[0] == "bash"] == [RUNNER.app]
    assert json.loads(pending.read_text(encoding="utf-8")) == []


def test_a_dry_run_changes_nothing(
    loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO")
    secrets.sync(loaded, dokku(), credentials, tmp_path / "pending", True)
    assert servers.calls("config:set") == [] and [command for command in servers.commands if command[0] == "bash"] == []
    assert "would set DISCORD_BOT_TOKEN on mado/retro-speedlab-backend" in caplog.text
    assert "would ps:rebuild mado/retro-speedlab-backend" in caplog.text
    assert "would ps:restart kamado/retro-speedlab-runner once it is idle" in caplog.text


def test_a_key_missing_in_the_vault_fails_and_unsets_nothing(
    loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path
) -> None:
    del servers.vault["UPLOAD_API_KEY"]
    with pytest.raises(SyncError, match="UPLOAD_API_KEY"):
        secrets.sync(loaded, dokku(), credentials, tmp_path / "pending", False)
    assert servers.calls("config:") == []
    assert servers.commands[-1][1] == "lock"


def test_sync_env_must_be_private(loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path) -> None:
    credentials.chmod(0o644)
    with pytest.raises(SyncError, match="mode 600"):
        secrets.sync(loaded, dokku(), credentials, tmp_path / "pending", False)
    assert servers.commands == []


def test_values_never_reach_logs_output_or_errors(
    loaded: Secrets,
    servers: Servers,
    credentials: Path,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level("DEBUG")
    pending = tmp_path / "pending"
    secrets.sync(loaded, dokku(), credentials, pending, True)
    secrets.sync(loaded, dokku(), credentials, pending, False)
    monkeypatch.setattr(secrets, "run", echoing_failure)
    with pytest.raises(SyncError) as failure:
        dokku().set(BACKEND, {"DISCORD_BOT_TOKEN": NEW_TOKEN})
    seen = caplog.text + "".join(capsys.readouterr()) + str(failure.value) + pending.read_text(encoding="utf-8")
    for value in [NEW_TOKEN, GITHUB_TOKEN, UPLOAD_KEY, "client-secret-3e1", "master-8b4", "session-key"]:
        assert value not in seen and base64.b64encode(value.encode()).decode() not in seen


def test_migrate_creates_missing_items_from_dokku_and_reports_differing_ones(
    loaded: Secrets, servers: Servers, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("BW_SESSION", "owner-session")
    servers.config[BACKEND]["DISCORD_BOT_TOKEN"] = NEW_TOKEN
    servers.config[RUNNER]["DISCORD_BOT_TOKEN"] = NEW_TOKEN
    servers.vault = {"UPLOAD_API_KEY": "newer-in-the-vault"}
    with pytest.raises(SyncError, match="UPLOAD_API_KEY"):
        secrets.migrate(loaded, dokku())
    assert servers.vault == {
        "UPLOAD_API_KEY": "newer-in-the-vault",
        "DISCORD_BOT_TOKEN": NEW_TOKEN,
        "GITHUB_TOKEN@retro-speedlab-backend": GITHUB_TOKEN,
    }
    assert all(NEW_TOKEN not in " ".join(command) for command in servers.commands)
    assert NEW_TOKEN not in caplog.text


def test_migrate_refuses_targets_that_disagree(
    loaded: Secrets, servers: Servers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BW_SESSION", "owner-session")
    servers.config[RUNNER]["DISCORD_BOT_TOKEN"] = "other"
    del servers.config[HOSTS_APP]["UPLOAD_API_KEY"]
    with pytest.raises(SyncError, match="DISCORD_BOT_TOKEN differs.*UPLOAD_API_KEY is missing on mado/"):
        secrets.migrate(loaded, dokku())
    assert servers.calls("create") == []


def test_only_a_second_failure_in_a_row_is_reported_and_a_good_run_starts_over(
    loaded: Secrets, servers: Servers, credentials: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    failed = tmp_path / "failed"
    reported: list[str] = []
    monkeypatch.setattr(secrets, "report", reported.append)
    monkeypatch.setattr(secrets, "FAILED_FILE", failed)
    monkeypatch.setattr(secrets, "AUTODEPLOY_LOCK", tmp_path / "lock")
    monkeypatch.setattr(secrets, "SYNC_ENV", credentials)
    monkeypatch.setattr(secrets, "PENDING_FILE", tmp_path / "pending")
    secrets.report_repeated("SyncError: syncing the vault failed with exit code 1", failed)
    assert reported == []
    secrets.locked_sync(loaded, dokku())
    secrets.report_repeated("SyncError: syncing the vault failed with exit code 1", failed)
    assert reported == []
    secrets.report_repeated("SyncError: the vault has no item X", failed)
    assert reported == ["SyncError: the vault has no item X"]


AIRFLOW_IDLE_TOP = """PID ARGS
1 /usr/bin/tini -- airflow standalone
42 airflow worker -- LocalExecutor: <idle>
"""
AIRFLOW_BUSY_TOP = """PID ARGS
1 /usr/bin/tini -- airflow standalone
42 airflow worker -- LocalExecutor: ['airflow', 'tasks', 'run', 'lake_batch', 'gold', 'manual__2026']
"""


@pytest.mark.parametrize(("top", "idle"), [(AIRFLOW_IDLE_TOP, True), (AIRFLOW_BUSY_TOP, False)])
def test_the_lake_restarts_for_a_secret_only_when_no_airflow_task_runs(tmp_path: Path, top: str, idle: bool) -> None:
    processes = tmp_path / "top"
    processes.write_text(top, encoding="utf-8")
    check, _ = secrets.IDLE["retro-speedlab-lakehouse"]
    fakes = f'set_dags() {{ :; }}\nsleep() {{ :; }}\nsudo() {{ cat "{processes}"; }}'
    script = f'source "{secrets.AUTODEPLOY_SCRIPT}"\n{fakes}\n{check}'

    assert subprocess.run(["bash", "-c", script], check=False).returncode == (0 if idle else 1)
