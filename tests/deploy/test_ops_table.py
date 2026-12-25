import json
import re
from pathlib import Path

import pytest
from ops_gate.approval import Refused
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
VOLUMES = ["/usr/bin/docker", "volume", "prune"]
JOURNAL = ["/usr/bin/journalctl", "--vacuum-size=500M"]
STORAGE = ["/usr/bin/du", "-xh", "--max-depth=2", "--threshold=1G", "/var/lib/dokku/data"]
DOKKU = "/usr/bin/dokku"
SYSTEMCTL = "/usr/bin/systemctl"
SUDOERS_ESCAPE = re.compile(r"\\([,:=\\])")
APP_COMMANDS = ("ps:report {app}", "logs {app} --num 10", "ps:restart {app}")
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
    gate(table, "mado", APPROVER, command, tmp_path / "state.json", host.run)
    return host


@when(parsers.parse('the maintainer runs "{command}" on main {times:d} times'), target_fixture="host")
def runs_again(table: Table, command: str, times: int, tmp_path: Path) -> Host:
    host = Host()
    for _ in range(times):
        gate(table, "mado", APPROVER, command, tmp_path / "state.json", host.run)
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


@then("the gate runs systemctl start nginx under sudo")
def started(host: Host) -> None:
    assert host.commands == [[*SUDO, SYSTEMCTL, "start", "nginx"]]


@then(parsers.parse("sudo lets systemctl only start {listed}"))
def systemctl_allowed(table: Table, listed: str) -> None:
    units = "|".join(names(listed))
    rules = {line for line in sudoers(table).splitlines() if f" {SYSTEMCTL} " in line}
    assert rules == {f"maintainer-ops ALL=(root) NOPASSWD: {SYSTEMCTL} ^start ({units})$"}


@then("the journal verb reads every unit start-unit starts")
def journal_reads(table: Table) -> None:
    assert set(table["arguments"]["core_unit"]["values"]) <= set(table["arguments"]["unit"]["values"])


@then("the gate runs journalctl --vacuum-size=500M under sudo")
def vacuumed(host: Host) -> None:
    assert host.commands == [[*SUDO, *JOURNAL]]


@then("it counts as one guarded repair")
def one_guarded_repair(tmp_path: Path) -> None:
    assert len(json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["calls"]["guarded-repairs"]) == 1


@then(parsers.parse('"{command}" is refused as over the guarded-repairs limit'))
def over_limit(table: Table, command: str, tmp_path: Path) -> None:
    with pytest.raises(Refused, match="guarded-repairs are limited"):
        gate(table, "mado", APPROVER, command, tmp_path / "state.json", Host().run)


@then(parsers.parse('"{command}" is refused as not a valid {argument}'))
def refused_argument(table: Table, command: str, argument: str, tmp_path: Path) -> None:
    with pytest.raises(Refused, match=f"is not a valid {argument}$"):
        gate(table, "mado", APPROVER, command, tmp_path / "state.json", Host().run)


@then("no verb is of the approval class")
def no_approvals(table: Table) -> None:
    assert {entry["class"] for entry in table["verbs"].values()} == {"read", "repair"}


@then("no verb runs docker volume prune")
def no_volume_prune(table: Table) -> None:
    steps = [step for entry in table["verbs"].values() for step in entry["steps"]]
    assert not [step for step in steps if step[: len(VOLUMES)] == VOLUMES]


@then("the gate also measures every app storage folder over 1 GB under /var/lib/dokku/data")
def storage_measured(host: Host) -> None:
    assert [*SUDO, *STORAGE] in host.commands


def names(listed: str) -> list[str]:
    return re.split(r", | and ", listed)


# sudo matches each app verb's command against its drop-in line, so the line decides which apps the gate reaches
def sudo_allows(table: Table, app: str) -> list[bool]:
    lines = [line.partition(f"{DOKKU} ")[2] for line in sudoers(table).splitlines() if f" {DOKKU} ^" in line]
    patterns = [SUDOERS_ESCAPE.sub(r"\1", line) for line in lines]
    return [any(re.fullmatch(found, command.format(app=app)) for found in patterns) for command in APP_COMMANDS]


@then(parsers.parse("sudo lets the app verbs reach {listed}"))
def reaches(table: Table, listed: str) -> None:
    assert all(all(sudo_allows(table, app)) for app in names(listed))


@then(parsers.parse("sudo keeps the app verbs from {listed}"))
def kept_from(table: Table, listed: str) -> None:
    assert not any(any(sudo_allows(table, app)) for app in names(listed))
