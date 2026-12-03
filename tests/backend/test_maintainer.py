import asyncio
import hashlib
import time

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ops_gate.approval import verify_run, verify_table
from sqlalchemy import event
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import OPS_SIGNING_KEY
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.ops import PURPOSE
from retrospeedlab.backend.promotion.router import interactions_router
from retrospeedlab.backend.tech_stack.maintainer import read_maintainer_analytics
from tests.backend.test_promotion import APPROVER, SETTINGS, clicked

UPLOAD = {"X-API-Key": "upload-key"}
GATE_KEY = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(OPS_SIGNING_KEY)).public_key().public_bytes_raw()
GATE_SECONDS = 900
RUN = {"finished_at": "2026-10-30T21:00:00Z", "pull_requests": 1, "resolved_issues": 3}

client = TestClient(app)


def test_maintainer_runs_add_up_on_the_tech_stack() -> None:
    Base.metadata.create_all(engine)

    client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers=UPLOAD)
    client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers=UPLOAD)
    client.put("/maintainer/runs/2026-10-30T2215", json={**RUN, "pull_requests": 0}, headers=UPLOAD)
    with Session(engine) as session:
        analytics = read_maintainer_analytics(session)

    assert (analytics.runs, analytics.pull_requests, analytics.resolved_issues) == (2, 1, 6)


def test_only_the_maintainer_may_report_a_run() -> None:
    assert client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers={"X-API-Key": "wrong"}).status_code == 401


def test_the_action_poll_reads_the_database_off_the_event_loop() -> None:
    Base.metadata.create_all(engine)
    queries_on_event_loop: list[bool] = []

    def record_query_thread(*args: object) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            queries_on_event_loop.append(False)
        else:
            queries_on_event_loop.append(True)

    event.listen(engine, "before_cursor_execute", record_query_thread)
    try:
        assert client.get("/maintainer/actions?wait=0", headers=UPLOAD).json() == []
    finally:
        event.remove(engine, "before_cursor_execute", record_query_thread)

    assert queries_on_event_loop == [False]


def button(user: str, custom_id: str) -> dict:
    return {
        "type": 3,
        "application_id": "1234",
        "token": "interaction-token",
        "member": {"user": {"id": user}},
        "data": {"custom_id": custom_id},
    }


def maintainer_button(user: str) -> dict:
    return button(user, "maintainer:item-42:work")


def test_only_the_owners_maintainer_clicks_wait_for_the_maintainer() -> None:
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    discord = TestClient(interactions)
    Base.metadata.create_all(engine)

    assert clicked(discord, maintainer_button("42"), "5")["data"]["flags"] == 64
    assert clicked(discord, maintainer_button(APPROVER), "6") == {"type": 6}
    waiting = client.get("/maintainer/actions?wait=0", headers=UPLOAD).json()

    assert [(action["surface"], action["component"]) for action in waiting] == [("item-42", "work")]
    assert (waiting[0]["application"], waiting[0]["token"]) == ("1234", "interaction-token")
    assert client.delete(f"/maintainer/actions/{waiting[0]['id']}", headers=UPLOAD).status_code == 204
    assert client.delete(f"/maintainer/actions/{waiting[0]['id']}", headers=UPLOAD).status_code == 404
    assert client.get("/maintainer/actions?wait=1", headers=UPLOAD).json() == []
    assert client.get("/maintainer/actions?wait=0", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/maintainer/actions?wait=26", headers=UPLOAD).status_code == 422


def test_only_the_owners_done_click_asks_the_maintainer_to_check_again() -> None:
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    discord = TestClient(interactions)
    Base.metadata.create_all(engine)

    assert clicked(discord, button("42", "maintainer:item_42:check"), "5")["data"]["flags"] == 64
    assert clicked(discord, button(APPROVER, "maintainer:item_42:check"), "6") == {"type": 6}
    [waiting] = client.get("/maintainer/actions?wait=0", headers=UPLOAD).json()

    assert (waiting["surface"], waiting["component"]) == ("item_42", "check")
    assert client.delete(f"/maintainer/actions/{waiting['id']}", headers=UPLOAD).status_code == 204


TABLE = 'hosts = ["main", "home-lab"]\n'
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def enable_button(component: str) -> dict:
    return button(APPROVER, f"maintainer:item_7:{component}")


def test_the_owners_enable_click_signs_the_merged_table_for_each_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ops, "merged_table", lambda prefix: (COMMIT, TABLE))
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    discord = TestClient(interactions)
    Base.metadata.create_all(engine)

    reply = clicked(discord, enable_button(f"enable_{COMMIT[:16]}"), "7")["data"]["content"]
    assert reply == "Signed that ops table for main, home-lab."
    [approval] = client.get("/maintainer/ops-approvals/main").json()
    digest = hashlib.sha256(TABLE.encode()).hexdigest()

    assert (approval["commit"], approval["digest"], approval["table"]) == (COMMIT, digest, TABLE)
    assert verify_table(GATE_KEY, PURPOSE, "main", approval, int(time.time()), GATE_SECONDS) == TABLE
    assert len(client.get("/maintainer/ops-approvals/home-lab").json()) == 1
    assert client.get("/maintainer/ops-approvals/elsewhere").json() == []


def test_a_second_enable_click_for_the_same_commit_signs_nothing_and_no_click_blocks_the_event_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commit = "fedcba9876543210fedcba9876543210fedcba98"
    monkeypatch.setattr(ops, "merged_table", lambda prefix: (commit, TABLE))
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    discord = TestClient(interactions)
    Base.metadata.create_all(engine)
    on_event_loop: list[bool] = []

    def record_query_thread(*args: object) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            on_event_loop.append(False)
        else:
            on_event_loop.append(True)

    event.listen(engine, "before_cursor_execute", record_query_thread)
    try:
        first = clicked(discord, enable_button(f"enable_{commit[:16]}"), "21")["data"]["content"]
        again = clicked(discord, enable_button(f"enable_{commit[:16]}"), "22")["data"]["content"]
    finally:
        event.remove(engine, "before_cursor_execute", record_query_thread)

    assert first == "Signed that ops table for main, home-lab."
    assert again == f"Nothing changed: {commit[:16]} is signed already"
    assert [approval["commit"] for approval in client.get("/maintainer/ops-approvals/main").json()].count(commit) == 1
    assert on_event_loop and not any(on_event_loop)


def test_an_enable_click_for_a_commit_off_main_signs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    def off_main(prefix: str) -> tuple[str, str]:
        raise ValueError(f"{prefix} is not on main")

    monkeypatch.setattr(ops, "merged_table", off_main)
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    discord = TestClient(interactions)
    Base.metadata.create_all(engine)
    before = client.get("/maintainer/actions?wait=0", headers=UPLOAD).json()

    assert clicked(discord, enable_button("enable_ffffffffffffffff"), "8")["data"]["flags"] == 64
    assert client.get("/maintainer/actions?wait=0", headers=UPLOAD).json() == before


def test_only_a_commit_prefix_reaches_github() -> None:
    with pytest.raises(ValueError, match="not a commit"):
        ops.merged_table("main...evil")


PROPOSAL = {"id": "0a1b2c3d", "host": "main", "words": ["vacuum-journal", "500M"]}


def owner_discord() -> TestClient:
    interactions = FastAPI()
    interactions.include_router(interactions_router(SETTINGS, None))
    Base.metadata.create_all(engine)
    return TestClient(interactions)


def test_the_owners_approve_signs_exactly_the_proposed_step_once() -> None:
    discord = owner_discord()
    assert client.post("/maintainer/ops-proposals", json=PROPOSAL, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.post("/maintainer/ops-proposals", json=PROPOSAL, headers=UPLOAD).status_code == 204
    assert client.get("/maintainer/ops-proposals/0a1b2c3d/approval", headers=UPLOAD).status_code == 404

    reply = clicked(discord, enable_button("approve_0a1b2c3d"), "9")["data"]["content"]
    signed = client.get("/maintainer/ops-proposals/0a1b2c3d/approval", headers=UPLOAD).json()
    token = f"approval={signed['expiry']}.{signed['nonce']}.{signed['signature']}"
    words = ("vacuum-journal", "500M")

    assert reply == "Approved `vacuum-journal 500M` on main; it runs once within 14 minutes."
    assert verify_run(GATE_KEY, PURPOSE, "main", words, token, int(time.time()), GATE_SECONDS)[0] == signed["nonce"]
    again = clicked(discord, enable_button("approve_0a1b2c3d"), "10")["data"]["content"]
    assert again == "Nothing changed: 0a1b2c3d is approved already"
    assert client.get("/maintainer/ops-proposals/0a1b2c3d/approval", headers=UPLOAD).json() == signed


def test_an_unproposed_or_odd_step_is_never_signed() -> None:
    discord = owner_discord()
    before = client.get("/maintainer/actions?wait=0", headers=UPLOAD).json()

    reply = clicked(discord, enable_button("approve_ffffffff"), "11")["data"]["content"]
    assert reply == "Nothing changed: ffffffff was never proposed"
    assert client.get("/maintainer/actions?wait=0", headers=UPLOAD).json() == before
    for words in (["vacuum-journal", "500M; id"], ["$(id)"], []):
        odd = {**PROPOSAL, "id": "1b2c3d4e", "words": words}
        assert client.post("/maintainer/ops-proposals", json=odd, headers=UPLOAD).status_code == 422


def test_the_owners_deny_reaches_the_maintainer_and_the_step_is_never_signed() -> None:
    discord = owner_discord()
    denied = {**PROPOSAL, "id": "2c3d4e5f"}
    assert client.post("/maintainer/ops-proposals", json=denied, headers=UPLOAD).status_code == 204

    stranger = clicked(discord, button("42", "maintainer:item_7:deny_2c3d4e5f"), "12")["data"]["content"]
    reply = clicked(discord, enable_button("deny_2c3d4e5f"), "13")["data"]["content"]
    waiting = client.get("/maintainer/actions?wait=0", headers=UPLOAD).json()
    approve = clicked(discord, enable_button("approve_2c3d4e5f"), "14")["data"]["content"]
    again = clicked(discord, enable_button("deny_2c3d4e5f"), "15")["data"]["content"]

    assert stranger == "Only the owner works on the maintainer's queue."
    assert reply == "Denied 2c3d4e5f: the backend never signs it."
    assert ("item_7", "deny_2c3d4e5f") in [(action["surface"], action["component"]) for action in waiting]
    assert approve == "Nothing changed: 2c3d4e5f is denied"
    assert again == "Nothing changed: 2c3d4e5f is denied"
    assert client.get("/maintainer/ops-proposals/2c3d4e5f/approval", headers=UPLOAD).status_code == 404
    assert clicked(discord, enable_button("deny_0a1b2c3d"), "16")["data"]["content"] == (
        "Nothing changed: 0a1b2c3d is approved already"
    )
