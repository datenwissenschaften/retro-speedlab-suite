import hashlib
import html
import re
import secrets
import time
from base64 import urlsafe_b64encode
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from ops_gate.approval import verify_run, verify_table
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.addresses import API_URL
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.ops import PURPOSE
from retrospeedlab.console import CONSOLE_URL
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS, UPLOAD

scenarios("features/owner_decisions.feature")

OWNER = "1001"
STRANGER = "4242"
TABLE = 'hosts = ["main", "home-lab"]\n'
LINK = re.compile(r'href="(https://discord\.com/[^"]+)"')


def browser() -> TestClient:
    return TestClient(app, base_url=API_URL, follow_redirects=False)


@pytest.fixture
def world() -> dict[str, Any]:
    Base.metadata.create_all(engine)
    return {"owner": browser()}


@given(parsers.parse('the steward proposed "{step}" on {host}'))
def proposed(world: dict[str, Any], step: str, host: str) -> None:
    world["proposal"], world["words"], world["host"] = secrets.token_hex(4), tuple(step.split(" ")), host
    body = {"id": world["proposal"], "host": host, "words": step.split(" ")}
    assert world["owner"].post("/maintainer/ops-proposals", json=body, headers=UPLOAD).status_code == 204


@given("main of the suite holds an ops table for main and home-lab")
def merged_table(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    world["commit"] = secrets.token_hex(20)
    monkeypatch.setattr(ops, "merged_table", lambda prefix: (world["commit"], TABLE))


def opened(world: dict[str, Any], client: TestClient, component: str) -> None:
    world["component"], world["page"] = component, client.get(f"/maintainer/decisions/{component}")


@when(parsers.parse("the owner opens the decision page to {verb} it"))
def owner_opens(world: dict[str, Any], verb: str) -> None:
    opened(world, world["owner"], f"{verb}_{world['proposal']}")


@when("the owner opens the decision page to enable that commit")
def owner_enables(world: dict[str, Any]) -> None:
    opened(world, world["owner"], f"enable_{world['commit'][:16]}")


@when("someone else opens the decision page to approve it")
def someone_else_opens(world: dict[str, Any]) -> None:
    opened(world, browser(), f"approve_{world['proposal']}")


@when(parsers.parse('the owner opens the decision page for "{component}"'))
def owner_opens_component(world: dict[str, Any], component: str) -> None:
    opened(world, world["owner"], component)


def discord_link(world: dict[str, Any]) -> dict[str, list[str]]:
    found = LINK.search(world["page"].text)
    assert found is not None
    return parse_qs(urlsplit(html.unescape(found[1])).query)


def confirmed(world: dict[str, Any], client: TestClient, user: str) -> None:
    query = discord_link(world)
    with respx.mock:
        token = respx.post(TOKEN_URL).respond(json={"access_token": "token"})
        respx.get(USER_URL).respond(json={"id": user, "username": "owner", "global_name": None, "avatar": None})
        world["answer"] = client.get("/maintainer/decisions/discord", params={"code": "c", "state": query["state"][0]})
    world["exchanged"] = parse_qs(token.calls.last.request.content.decode()) if token.called else None


@when("Discord confirms the owner")
def owner_confirmed(world: dict[str, Any]) -> None:
    confirmed(world, world["owner"], OWNER)


@when("Discord confirms another account")
def stranger_confirmed(world: dict[str, Any]) -> None:
    confirmed(world, world["owner"], STRANGER)


@when("Discord confirms the owner in another browser")
def confirmed_elsewhere(world: dict[str, Any]) -> None:
    confirmed(world, world["owner"], OWNER)


@then("the page shows the step and asks for a Discord sign-in with PKCE and consent")
def asks_sign_in(world: dict[str, Any]) -> None:
    page = world["page"]
    assert page.status_code == 200 and "vacuum-journal 500M" in html.unescape(page.text)
    query = discord_link(world)
    assert (query["scope"], query["prompt"], query["code_challenge_method"]) == (["identify"], ["consent"], ["S256"])
    assert query["redirect_uri"] == [f"{API_URL}/maintainer/decisions/discord"]
    world["challenge"] = query["code_challenge"][0]


@then("the owner is back in the console with the decision")
def back_in_console(world: dict[str, Any]) -> None:
    answer = world["answer"]
    assert answer.status_code == 303, answer.text
    assert answer.headers["location"] == f"{CONSOLE_URL}/?decided={world['component']}"
    verifier = world["exchanged"]["code_verifier"][0]
    challenge = urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    assert challenge == discord_link(world)["code_challenge"][0]


@then("the steward gets a run approval for exactly that step")
def run_approval(world: dict[str, Any]) -> None:
    signed = world["owner"].get(f"/maintainer/ops-proposals/{world['proposal']}/approval", headers=UPLOAD).json()
    token = f"approval={signed['expiry']}.{signed['nonce']}.{signed['signature']}"
    verified = verify_run(GATE_KEY, PURPOSE, world["host"], world["words"], token, int(time.time()), GATE_SECONDS)
    assert verified[0] == signed["nonce"]


@then("the page refuses the decision")
def refused(world: dict[str, Any]) -> None:
    assert world["answer"].status_code in (httpx.codes.BAD_REQUEST, httpx.codes.FORBIDDEN, httpx.codes.CONFLICT)
    assert "location" not in world["answer"].headers


@then("the step is not signed")
def not_signed(world: dict[str, Any]) -> None:
    approval = world["owner"].get(f"/maintainer/ops-proposals/{world['proposal']}/approval", headers=UPLOAD)
    assert approval.status_code == 404


@then("main and home-lab each have the table signed")
def tables_signed(world: dict[str, Any]) -> None:
    for host in ("main", "home-lab"):
        found = world["owner"].get(f"/maintainer/ops-approvals/{host}").json()
        [approval] = [kept for kept in found if kept["commit"] == world["commit"]]
        assert verify_table(GATE_KEY, PURPOSE, host, approval, int(time.time()), GATE_SECONDS) == TABLE


@then("the page says no such step waits")
def no_such_step(world: dict[str, Any]) -> None:
    assert world["page"].status_code == 404 and "approve_ffffffff" in world["page"].text
    assert LINK.search(world["page"].text) is None
