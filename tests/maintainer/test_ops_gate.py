import errno
import json
import secrets
import time
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from retrospeedlab.maintainer.gate import (
    APPROVAL,
    Refused,
    Table,
    approved_message,
    checked,
    gate,
    load_table,
    locked,
    sudoers,
    words_of,
)
from retrospeedlab.maintainer.ops import TABLE

BACKEND = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
KEY = BACKEND.public_key().public_bytes_raw()
SMALL = ("vacuum-journal", "200M")
FORGER = Ed25519PrivateKey.generate()
APPS = {"retro-speedlab-backend", "retro-speedlab-maintainer", "bugs"}
APP_LIST = "=====> My Apps\nbugs\nretro-speedlab-backend\nretro-speedlab-maintainer\n"


class FakeHost:
    def __init__(self) -> None:
        self.commands: list[list[str]] = []

    def __call__(self, command: list[str], seconds: int) -> tuple[int, str]:
        self.commands.append(command)
        return 0, APP_LIST if command[-1] == "apps:list" else "done"


@pytest.fixture
def table() -> Table:
    return load_table(TABLE)


@pytest.fixture
def state(tmp_path: Path) -> Path:
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"calls": {}, "used": {}}), encoding="utf-8")
    return path


def refused(table: Table, command: str) -> str:
    with pytest.raises(Refused) as raised:
        checked(table, words_of(command), lambda: APPS)
    return str(raised.value)


@pytest.mark.parametrize(
    "command",
    [
        "disk; rm -rf /",
        "disk && id",
        "app-status $(id)",
        "app-status `id`",
        "disk\nid",
        "app-logs  retro-speedlab-backend 10",
        "app-status ../etc",
        "app-status retro-speedlab-backend|sh",
        "",
    ],
)
def test_shell_metacharacters_and_odd_spacing_are_refused(table: Table, command: str) -> None:
    with pytest.raises(Refused):
        words_of(command)


def test_unknown_verbs_and_wrong_arguments_are_refused(table: Table) -> None:
    assert refused(table, "shell") == "shell is not a verb of this gate"
    assert refused(table, "app-logs retro-speedlab-backend 501") == "501 is not a valid lines"
    assert refused(table, "app-logs retro-speedlab-backend -5") == "-5 is not a valid lines"
    assert refused(table, "app-logs gone 10") == "gone is not a valid app"
    assert refused(table, "journal sshd 60") == "sshd is not a valid unit"
    assert refused(table, "journal docker 1441") == "1441 is not a valid minutes"
    assert refused(table, "prune-builder 23") == "23 is not a valid builder_hours"
    assert refused(table, "prune-images 71") == "71 is not a valid image_hours"
    assert refused(table, "disk now") == "disk takes 0 arguments"
    assert refused(table, "restart retro-speedlab-maintainer") == "retro-speedlab-maintainer is not a valid restartable"
    assert refused(table, "restart bugs") == "bugs is not a valid restartable"
    assert refused(table, "restart-guarded retro-speedlab-backend approval=1.2.3") == (
        "retro-speedlab-backend is not a valid guarded"
    )


def test_an_approval_verb_needs_a_token_and_a_plain_verb_takes_none(table: Table) -> None:
    assert refused(table, "retire") == "retire needs approval"
    assert refused(table, f"disk approval={int(time.time())}.{'0' * 32}.{'0' * 64}") == "disk takes no approval"


def test_a_valid_call_runs_only_its_fixed_command_through_sudo(table: Table, state: Path) -> None:
    host = FakeHost()
    code, output = gate(table, "main", KEY, "app-logs retro-speedlab-backend 120", state, host)

    assert code == 0
    assert host.commands == [
        ["/usr/bin/sudo", "--non-interactive", "--", "/usr/bin/dokku", "apps:list"],
        [
            "/usr/bin/sudo",
            "--non-interactive",
            "--",
            "/usr/bin/dokku",
            "logs",
            "retro-speedlab-backend",
            "--num",
            "120",
        ],
    ]
    assert output == "$ /usr/bin/dokku logs retro-speedlab-backend --num 120\ndone"


def test_at_most_three_repairs_run_per_hour_on_a_host(table: Table, state: Path) -> None:
    for _ in range(3):
        gate(table, "main", KEY, "prune-builder 48", state, FakeHost())
    with pytest.raises(Refused, match="repairs are limited to 3 per 3600 seconds"):
        gate(table, "main", KEY, "prune-images 96", state, FakeHost())
    gate(table, "main", KEY, "disk", state, FakeHost())

    kept = json.loads(state.read_text(encoding="utf-8"))
    kept["calls"]["repairs"] = [stamp - 3601 for stamp in kept["calls"]["repairs"]]
    state.write_text(json.dumps(kept), encoding="utf-8")
    gate(table, "main", KEY, "prune-images 96", state, FakeHost())


def approval(signer: Ed25519PrivateKey, host: str, words: tuple[str, ...], expiry: int) -> str:
    nonce = secrets.token_hex(16)
    return f"{APPROVAL}{expiry}.{nonce}.{signer.sign(approved_message(host, words, expiry, nonce)).hex()}"


def token(words: tuple[str, ...], expiry: int) -> str:
    return approval(BACKEND, "main", words, expiry)


def test_an_approval_runs_once_on_its_host_for_its_exact_command(table: Table, state: Path) -> None:
    given = token(("vacuum-journal", "500M"), int(time.time()) + 600)
    host = FakeHost()
    gate(table, "main", KEY, f"vacuum-journal 500M {given}", state, host)

    assert host.commands == [["/usr/bin/sudo", "--non-interactive", "--", "/usr/bin/journalctl", "--vacuum-size=500M"]]
    with pytest.raises(Refused, match="used already"):
        gate(table, "main", KEY, f"vacuum-journal 500M {given}", state, FakeHost())


def test_forged_unproposed_expired_foreign_or_too_long_approvals_are_refused(table: Table, state: Path) -> None:
    now = int(time.time())
    fresh = token(("vacuum-journal", "200M"), now + 600)
    cases = {
        f"vacuum-journal 200M {token(('vacuum-journal', '200M'), now - 1)}": "expired",
        f"vacuum-journal 200M {token(('vacuum-journal', '200M'), now + 3600)}": "lasts too long",
        f"vacuum-journal 1G {fresh}": "did not approve",
        f"vacuum-journal 200M {fresh[:-1]}{'0' if fresh[-1] != '0' else '1'}": "did not approve",
        f"vacuum-journal 200M {approval(FORGER, 'main', SMALL, now + 600)}": "did not approve",
        f"vacuum-journal 200M {approval(BACKEND, 'home-lab', SMALL, now + 600)}": "did not approve",
        f"retire {approval(BACKEND, 'main', SMALL, now + 600)}": "did not approve",
        "vacuum-journal 200M approval=12.34.56": "malformed",
    }
    for command, reason in cases.items():
        with pytest.raises(Refused, match=reason):
            gate(table, "main", KEY, command, state, FakeHost())
    assert json.loads(state.read_text(encoding="utf-8"))["used"] == {}


def test_kafka_topics_takes_no_arguments_and_runs_only_the_lakehouse_topic_command(table: Table, state: Path) -> None:
    host = FakeHost()
    code, output = gate(table, "home-lab", KEY, "kafka-topics", state, host)

    assert refused(table, "kafka-topics extra") == "kafka-topics takes 0 arguments"
    assert code == 0
    assert host.commands == [
        [
            "/usr/bin/sudo",
            "--non-interactive",
            "--",
            "/usr/bin/docker",
            "exec",
            "retro-speedlab-lakehouse.airflow.1",
            "python",
            "-m",
            "retrospeedlab.lake",
            "topics",
            "src/retrospeedlab/lake/config.yaml",
        ]
    ]
    assert output.startswith("$ /usr/bin/docker exec retro-speedlab-lakehouse.airflow.1")


def test_the_sudoers_drop_in_allows_exactly_the_table_commands(table: Table) -> None:
    lines = sudoers(table).splitlines()

    assert "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/dokku apps\\:list" in lines
    assert "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/dokku ps\\:retire" in lines
    assert "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/dokku ^ps\\:restart [a-z0-9-]+$" in lines
    assert (
        "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/docker ^builder prune --all --force --filter until\\=[0-9]+h$"
        in lines
    )
    assert "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/journalctl ^--vacuum-size\\=(200M|500M|1G)$" in lines
    assert (
        "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/docker exec retro-speedlab-lakehouse[.]airflow[.]1 python -m "
        "retrospeedlab[.]lake topics src/retrospeedlab/lake/config[.]yaml" in lines
    )
    assert len(lines) == len(set(lines))
    assert all(line.startswith("maintainer-ops ALL=(root) NOPASSWD: /usr/bin/") for line in lines)


def test_a_state_write_that_fails_on_a_full_disk_keeps_the_previous_state(
    state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = state.read_text(encoding="utf-8")

    def full(path: Path, content: str, encoding: str) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(Path, "write_text", full)
    with pytest.raises(OSError), locked(state) as kept:
        kept["calls"]["reads"] = [int(time.time())]
    monkeypatch.undo()
    assert state.read_text(encoding="utf-8") == before


@pytest.mark.parametrize(
    "program",
    ["/bin/sh", "/usr/bin/bash", "/usr/bin/python3", "/usr/bin/docker2", "docker", "/tmp/usr/bin/dokku"],
)
def test_a_table_whose_step_runs_a_program_off_the_allowlist_gets_no_sudoers_and_runs_nothing(
    table: Table, program: str, state: Path
) -> None:
    table["verbs"]["disk"]["steps"] = [[program, "-c", "id"]]
    host = FakeHost()

    with pytest.raises(Refused, match=f"{program} is not a program the ops gate runs"):
        sudoers(table)
    with pytest.raises(Refused, match=f"{program} is not a program the ops gate runs"):
        gate(table, "main", KEY, "disk", state, host)
    assert host.commands == []


def test_an_app_listing_off_the_allowlist_gets_no_sudoers(table: Table) -> None:
    table["apps"]["list"] = ["/usr/bin/env", "dokku", "apps:list"]

    with pytest.raises(Refused, match="/usr/bin/env is not a program the ops gate runs"):
        sudoers(table)
