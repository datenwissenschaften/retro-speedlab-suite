import json
import time
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ops_gate.approval import Refused, sign_run
from ops_gate.gate import gate
from ops_gate.sudoers import sudoers
from ops_gate.table import Table, load_table
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("features/ops_table.feature")

TABLE = Path(__file__).parents[2] / "deploy" / "ops" / "verbs.toml"
APPROVER = bytes(32)
SUDO = ["/usr/bin/sudo", "--non-interactive", "--"]
CAP = ["/usr/bin/docker", "builder", "prune", "--all", "--force", "--keep-storage"]
EMPTY_STATE: dict[str, dict[str, list[int]]] = {"calls": {}, "used": {}}
VOLUMES = ["/usr/bin/docker", "volume", "prune", "--force"]
STORAGE = ["/usr/bin/du", "-xh", "--max-depth=2", "--threshold=1G", "/var/lib/dokku/data"]
VOLUMES_SUDOERS = "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/docker volume prune --force"
CAP_SUDOERS = (
    "maintainer-ops ALL=(root) NOPASSWD: /usr/bin/docker ^builder prune --all --force --keep-storage (2GB|4GB)$"
)


class Host:
    def __init__(self) -> None:
        self.commands: list[list[str]] = []

    def run(self, command: list[str], seconds: int) -> tuple[int, str]:
        self.commands.append(command)
        return 0, "Total:\t0B\n"


@given("the ops verb table of the suite", target_fixture="table")
def table(tmp_path: Path) -> Table:
    (tmp_path / "state.json").write_text(json.dumps(EMPTY_STATE), encoding="utf-8")
    return load_table(TABLE)


@when(parsers.parse('the maintainer runs "{command}" on main'), target_fixture="host")
def runs(table: Table, command: str, tmp_path: Path) -> Host:
    host = Host()
    gate(table, "main", APPROVER, command, tmp_path / "state.json", host.run)
    return host


@when(parsers.parse('the owner approves "{command}" on main'), target_fixture="host")
def approved(table: Table, command: str, tmp_path: Path) -> Host:
    owner, host = Ed25519PrivateKey.generate(), Host()
    token = sign_run(owner, table["purpose"], "main", tuple(command.split(" ")), int(time.time()) + 60)
    approver = owner.public_key().public_bytes_raw()
    gate(table, "main", approver, f"{command} {token}", tmp_path / "state.json", host.run)
    return host


@then("the gate runs docker builder prune with --keep-storage 4GB under sudo")
def pruned(host: Host) -> None:
    assert host.commands == [[*SUDO, *CAP, "4GB"]]


@then("it counts as one repair")
def one_repair(tmp_path: Path) -> None:
    assert len(json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["calls"]["repairs"]) == 1


@then("the sudoers drop-in allows exactly the sizes 2GB and 4GB")
def allowed(table: Table) -> None:
    assert CAP_SUDOERS in sudoers(table).splitlines()


@then(parsers.parse('"{command}" is refused as not a valid cache_size'))
def refused(table: Table, command: str, tmp_path: Path) -> None:
    with pytest.raises(Refused, match="is not a valid cache_size"):
        gate(table, "main", APPROVER, command, tmp_path / "state.json", Host().run)


@then("the gate runs docker volume prune without --all under sudo")
def volumes_pruned(host: Host) -> None:
    assert host.commands == [[*SUDO, *VOLUMES]]


@then("the gate also measures every app storage folder over 1 GB under /var/lib/dokku/data")
def storage_measured(host: Host) -> None:
    assert [*SUDO, *STORAGE] in host.commands


@then("the sudoers drop-in allows exactly that command")
def volumes_allowed(table: Table) -> None:
    assert VOLUMES_SUDOERS in sudoers(table).splitlines()


@then(parsers.parse('"{command}" is refused as needing approval'))
def needs_approval(table: Table, command: str, tmp_path: Path) -> None:
    with pytest.raises(Refused, match="needs approval"):
        gate(table, "main", APPROVER, command, tmp_path / "state.json", Host().run)
