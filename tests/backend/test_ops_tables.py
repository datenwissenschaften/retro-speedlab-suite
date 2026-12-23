import secrets
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from ops_gate.approval import verify_table
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.owner import OwnerChannel
from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.commands import NOT_OWNER, owner_signed
from retrospeedlab.backend.maintainer.model import OpsApproval, OpsWidening
from retrospeedlab.backend.maintainer.ops import PURPOSE, SIGN_COMMAND, signed_table
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS, UPLOAD

scenarios("features/ops_tables.feature")

TABLE = (Path(__file__).parents[2] / "deploy" / "ops" / "verbs.toml").read_text(encoding="utf-8")
UPTIME = (
    '\n[verbs.uptime]\nclass = "read"\nlimit = "reads"\nabout = "Uptime."\narguments = []\nsteps = [["/usr/bin/df"]]\n'
)
KAFKA_TOPICS = TABLE[TABLE.index("[verbs.kafka-topics]") : TABLE.index("[verbs.retire]")]
CHANGES = {
    "a reworded verb": TABLE.replace('about = "Every Docker container', 'about = "All Docker containers'),
    "one verb fewer": TABLE.replace(KAFKA_TOPICS, ""),
    "at most 200 app log lines": TABLE.replace("maximum = 500", "maximum = 200"),
    "two repairs an hour": TABLE.replace("[limits.repairs]\ncalls = 3", "[limits.repairs]\ncalls = 2"),
    "a new verb over the programs": TABLE + UPTIME,
    "a restart that runs other steps": TABLE.replace('"ps:restart", "{restartable}"', '"ps:rebuild", "{restartable}"'),
    "ten repairs an hour": TABLE.replace("[limits.repairs]\ncalls = 3", "[limits.repairs]\ncalls = 10"),
    "at most 5000 app log lines": TABLE.replace("maximum = 500", "maximum = 5000"),
    "sshd among the journal units": TABLE.replace('values = ["docker",', 'values = ["sshd", "docker",'),
    "hour-long steps": TABLE.replace("step_seconds = 600", "step_seconds = 3600"),
    "nan repairs an hour": TABLE.replace("[limits.repairs]\ncalls = 3", "[limits.repairs]\ncalls = nan"),
    "an output ceiling of zero": TABLE.replace("output_characters = 12000", "output_characters = 0"),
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
OWNER = "1001"
STRANGER = "4242"

client = TestClient(app)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    with Session(engine) as session:
        session.execute(delete(OpsApproval))
        session.execute(delete(OpsWidening))
        session.commit()
    told: list[tuple[str, bool]] = []

    async def tell(owner: OwnerChannel, text: str, mention: bool) -> None:
        told.append((text, mention))

    monkeypatch.setattr(ops, "OWNER", OwnerChannel("bot-token", "owner-channel", OWNER))
    monkeypatch.setattr(ops, "tell", tell)
    return {"commit": secrets.token_hex(20), "told": told}


def holds(monkeypatch: pytest.MonkeyPatch, table: str) -> None:
    monkeypatch.setattr(ops, "merged_table", lambda commit: (commit, table))


@given("the gates run the signed ops table")
def gates_run(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    holds(monkeypatch, TABLE)
    with Session(engine) as session:
        signed_table(session, secrets.token_hex(20), int(time.time()), by_owner=True)
        session.commit()


@given("the owner was asked to sign it")
def asked_once(world: dict[str, Any]) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD).status_code == 409
    assert len(world["told"]) == 1


@when(parsers.parse("the gates then run the signed ops table with {change}"))
def newer_signed(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    holds(monkeypatch, CHANGES[change])
    with Session(engine) as session:
        signed_table(session, secrets.token_hex(20), int(time.time()), by_owner=True)
        session.commit()
    holds(monkeypatch, world["table"])


@given("no ops table was signed yet")
def nothing_signed_yet(world: dict[str, Any]) -> None:
    with Session(engine) as session:
        assert session.scalars(select(OpsApproval)).first() is None


@given(parsers.parse("main holds the ops table with {change}"))
def on_main(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    world["table"] = CHANGES[change]
    assert world["table"] != TABLE
    holds(monkeypatch, world["table"])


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


@when(parsers.parse("the owner uses /{command} on that commit"))
def owner_signs(world: dict[str, Any], command: str) -> None:
    assert command == SIGN_COMMAND
    world["said"] = owner_signed(OWNER, OWNER, world["commit"])


@when(parsers.parse("someone else uses /{command} on that commit"))
def stranger_signs(world: dict[str, Any], command: str) -> None:
    assert command == SIGN_COMMAND
    world["said"] = owner_signed(OWNER, STRANGER, world["commit"])


@when("a later commit of main holds the same table")
def later_commit(world: dict[str, Any]) -> None:
    world["commit"] = secrets.token_hex(20)


def signed(world: dict[str, Any], host: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = client.get(f"/maintainer/ops-approvals/{host}").json()
    return [kept for kept in found if kept["commit"] == world["commit"]]


@then("mado and kura each have the table signed")
def tables_signed(world: dict[str, Any]) -> None:
    if "answer" in world:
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


@then("the owner is told nothing")
def told_nothing(world: dict[str, Any]) -> None:
    assert world["told"] == []


@then(parsers.parse("the owner is told once, by mention, that {field} widens and how to sign it"))
def told_once(world: dict[str, Any], field: str) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD).status_code == 409
    [(text, mention)] = world["told"]
    assert mention
    assert field in text
    assert f"/{SIGN_COMMAND} commit:{world['commit']}" in text


@then("the owner is told the table is signed")
def told_signed(world: dict[str, Any]) -> None:
    assert world["said"].startswith("Signed") and world["commit"] in world["said"]


@then("they are told that only the owner may")
def told_not_owner(world: dict[str, Any]) -> None:
    assert world["said"] == NOT_OWNER


@then(parsers.parse("the owner is told it is not signed, naming {field}"))
def told_not_signed(world: dict[str, Any], field: str) -> None:
    assert "not signed" in world["said"] and field in world["said"]


@then("the owner is asked a second time")
def asked_again(world: dict[str, Any]) -> None:
    assert world["answer"].status_code == 409
    assert len(world["told"]) == 2
