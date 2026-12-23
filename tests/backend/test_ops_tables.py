import secrets
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from ops_gate.approval import verify_table
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import SUITE_REPOSITORY
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.owner import OwnerChannel
from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.commands import NOT_OPEN, NOT_OWNER, owner_signed, pressed
from retrospeedlab.backend.maintainer.model import OpsApproval, OpsAsk
from retrospeedlab.backend.maintainer.ops import PURPOSE, SIGN_BUTTON, SIGN_COMMAND, signed_table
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
    "a new verb over the programs and ten repairs an hour": (
        TABLE.replace("[limits.repairs]\ncalls = 3", "[limits.repairs]\ncalls = 10") + UPTIME
    ),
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
LONG_VERBS = "".join(
    UPTIME.replace("[verbs.uptime]", f"[verbs.uptime-{number}]").replace('"Uptime."', f'"{"Uptime. " * 60}"')
    for number in range(20)
)
CHANGES["twenty new verbs of long descriptions"] = TABLE + LONG_VERBS
HOSTS = ("mado", "kura")
OWNER = "1001"
STRANGER = "4242"
ASK_MESSAGES = 1300000000000000000

client = TestClient(app)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    with Session(engine) as session:
        session.execute(delete(OpsApproval))
        session.execute(delete(OpsAsk))
        session.commit()
    posted: list[tuple[str, dict[str, Any]]] = []
    deleted: list[str] = []

    async def post_message(token: str, channel: str, body: dict[str, Any], attachment: None) -> str:
        assert (token, channel) == ("bot-token", "owner-channel")
        if world["discord_refuses"]:
            raise httpx.ConnectError("Discord is down")
        posted.append((str(ASK_MESSAGES + len(posted)), body))
        return posted[-1][0]

    async def delete_message(token: str, channel: str, message: str) -> None:
        assert (token, channel) == ("bot-token", "owner-channel")
        if world["discord_down"]:
            raise httpx.ConnectError("Discord is down")
        deleted.append(message)

    monkeypatch.setattr(ops, "OWNER", OwnerChannel("bot-token", "owner-channel", OWNER))
    monkeypatch.setattr(ops, "post_message", post_message)
    monkeypatch.setattr(ops, "delete_message", delete_message)
    world: dict[str, Any] = {"commit": secrets.token_hex(20), "posted": posted, "deleted": deleted}
    world["discord_down"] = False
    world["discord_refuses"] = False
    return world


def open_asks() -> list[str]:
    with Session(engine) as session:
        return [ask.message for ask in session.scalars(select(OpsAsk))]


def holds(monkeypatch: pytest.MonkeyPatch, table: str) -> None:
    monkeypatch.setattr(ops, "merged_table", lambda commit: (commit, table))


@given("the gates run the signed ops table")
def gates_run(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    holds(monkeypatch, TABLE)
    world["running"] = secrets.token_hex(20)
    with Session(engine) as session:
        signed_table(session, world["running"], int(time.time()), by_owner=True)
        session.commit()


@given("Discord takes no new message")
def discord_refuses(world: dict[str, Any]) -> None:
    world["discord_refuses"] = True


@given("Discord deletes no message")
def discord_down(world: dict[str, Any]) -> None:
    world["discord_down"] = True


@when("the steward asks again for the commit the gates run")
def asks_for_running(world: dict[str, Any]) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['running']}", headers=UPLOAD).status_code == 204


@when("the owner presses Sign on the first ask")
def presses_first(world: dict[str, Any]) -> None:
    world["said"] = pressed(OWNER, OWNER, world["posted"][0][0])


@given("the owner was asked to sign it")
def asked_once(world: dict[str, Any]) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD).status_code == 409
    assert len(world["posted"]) == 1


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


@when(parsers.parse("a later commit of main holds the ops table with {change}"))
def later_table(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    world["commit"] = secrets.token_hex(20)
    on_main(world, monkeypatch, change)


@when("the owner presses Sign on the ask")
def owner_presses(world: dict[str, Any]) -> None:
    world["said"] = pressed(OWNER, OWNER, world["posted"][-1][0])


@when("someone else presses Sign on the ask")
def stranger_presses(world: dict[str, Any]) -> None:
    world["said"] = pressed(OWNER, STRANGER, world["posted"][-1][0])


@when("the owner presses Sign on an ask that is no longer open")
def presses_closed(world: dict[str, Any]) -> None:
    world["said"] = pressed(OWNER, OWNER, str(ASK_MESSAGES - 1))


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
    assert world["posted"] == []


@then(parsers.parse("the owner is asked once, by mention with a Sign button, naming {field}"))
def told_once(world: dict[str, Any], field: str) -> None:
    assert client.post(f"/maintainer/ops-tables/{world['commit']}", headers=UPLOAD).status_code == 409
    [(message, body)] = world["posted"]
    assert body["allowed_mentions"] == {"users": [OWNER]} and body["components"] == [SIGN_BUTTON]
    assert body["enforce_nonce"] and len(body["nonce"]) == 24
    assert field in body["content"] and SIGN_BUTTON["components"][0]["custom_id"] == SIGN_COMMAND
    assert open_asks() == [message]


@then("the owner reads the new verb with what it does, the looser limit and the short commit")
def short_ask(world: dict[str, Any]) -> None:
    [(_, body)] = world["posted"]
    commit = world["commit"]
    assert body["content"].splitlines() == [
        f"<@{OWNER}> 🔐 New server permissions need your signature",
        "New: uptime, Uptime.",
        "Looser: repairs limit",
        "Until you sign, the servers keep the last signed table. "
        f"[{commit[:7]}](<https://github.com/{SUITE_REPOSITORY}/commit/{commit}>)",
    ]


@then("the ask fits one Discord message, ends with the commit link and says how many lines it leaves out")
def long_ask(world: dict[str, Any]) -> None:
    [(_, body)] = world["posted"]
    lines = body["content"].splitlines()
    assert len(body["content"]) <= 2000 and lines[-1].endswith(f"/commit/{world['commit']}>)")
    assert lines[-2] == "…and 11 more lines, see the commit" and all(len(line) <= 150 for line in lines[1:-1])


@then("the ask is deleted")
def ask_deleted(world: dict[str, Any]) -> None:
    assert world["deleted"] == [world["posted"][0][0]] and open_asks() == []


@then("the ask stays")
def ask_stays(world: dict[str, Any]) -> None:
    assert world["deleted"] == [] and open_asks() == [world["posted"][0][0]]


@then("the first ask is deleted and the owner is asked a second time")
def ask_replaced(world: dict[str, Any]) -> None:
    assert world["answer"].status_code == 409
    [(first, _), (second, _)] = world["posted"]
    assert world["deleted"] == [first] and open_asks() == [second]


@then("the owner is asked a third time, and only the newest ask is open")
def asked_third(world: dict[str, Any]) -> None:
    assert world["answer"].status_code == 409
    [first, second, third] = [message for message, _ in world["posted"]]
    assert world["deleted"] == [first, second] and open_asks() == [third]


@then("the owner is told the ask is no longer open")
def told_not_open(world: dict[str, Any]) -> None:
    assert world["said"] == NOT_OPEN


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
    assert len(world["posted"]) == 2
