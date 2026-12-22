import secrets
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from ops_gate.approval import verify_table
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.ops import PURPOSE
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS, UPLOAD

scenarios("features/ops_tables.feature")

TABLE = (Path(__file__).parents[2] / "deploy" / "ops" / "verbs.toml").read_text(encoding="utf-8")
UPTIME = (
    '\n[verbs.uptime]\nclass = "read"\nlimit = "reads"\nabout = "Uptime."\narguments = []\nsteps = [["/usr/bin/df"]]\n'
)
CHANGES = {
    "a new verb over the existing programs": TABLE + UPTIME,
    "the maintainer app no longer never touched": TABLE.replace('never = ["retro-speedlab-maintainer"]', "never = []"),
    "the experiments database no longer guarded": TABLE.replace(
        'guarded = ["bugs", "retro-speedlab-experiments-postgres"]', 'guarded = ["bugs"]'
    ),
    "/usr/bin/bash among the programs": TABLE.replace(
        'programs = ["/usr/bin/df",', 'programs = ["/usr/bin/bash", "/usr/bin/df",'
    ),
    "a third host": TABLE.replace('hosts = ["mado", "kura"]', 'hosts = ["mado", "kura", "kamado"]'),
    "root as its user": TABLE.replace('user = "maintainer-ops"', 'user = "root"'),
}
HOSTS = ("mado", "kura")

client = TestClient(app)


@pytest.fixture
def world() -> dict[str, Any]:
    return {"commit": secrets.token_hex(20)}


@given(parsers.parse("main holds the ops table with {change}"))
def on_main(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    table = CHANGES[change]
    world["table"] = table
    monkeypatch.setattr(ops, "merged_table", lambda commit: (commit, table))


@given("a commit that is not on main")
def off_main(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(commit: str) -> tuple[str, str]:
        raise ValueError(f"{commit} is not on main of the suite")

    monkeypatch.setattr(ops, "merged_table", refused)


@when("the steward asks the backend to sign that commit")
def asks(world: dict[str, Any]) -> None:
    world["answer"] = client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD)


@when("someone without the upload key asks the backend to sign that commit")
def stranger_asks(world: dict[str, Any]) -> None:
    world["answer"] = client.post(f"/maintainer/ops-tables/{world['commit']}", headers={"X-API-Key": "wrong"})


def signed(world: dict[str, Any], host: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = client.get(f"/maintainer/ops-approvals/{host}").json()
    return [kept for kept in found if kept["commit"] == world["commit"]]


@then("mado and kura each have the table signed")
def tables_signed(world: dict[str, Any]) -> None:
    assert world["answer"].status_code == 204, world["answer"].text
    for host in HOSTS:
        [approval] = signed(world, host)
        assert verify_table(GATE_KEY, PURPOSE, host, approval, int(time.time()), GATE_SECONDS) == world["table"]


@then("asking again signs nothing more")
def signed_once(world: dict[str, Any]) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD).status_code == 204
    assert all(len(signed(world, host)) == 1 for host in HOSTS)


@then(parsers.parse("the backend refuses it, naming {field}"))
def refused(world: dict[str, Any], field: str) -> None:
    assert world["answer"].status_code == 409
    assert field in world["answer"].json()["detail"]


@then(parsers.parse("the backend answers {code:d}"))
def answers(world: dict[str, Any], code: int) -> None:
    assert world["answer"].status_code == code


@then("no host has the table signed")
def nothing_signed(world: dict[str, Any]) -> None:
    assert all(signed(world, host) == [] for host in HOSTS)
