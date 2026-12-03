import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ops_gate.approval import verify_run
from pytest_bdd import given, parsers, scenarios, then, when
from repo_steward import plans, runs
from repo_steward.backend import Backend, decision_url
from repo_steward.console.items import proposal_button
from repo_steward.plans import held_back
from repo_steward.proposals import Proposal
from repo_steward.state import new_id
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL
from retrospeedlab.backend.autonomy.router import router as autonomy_router
from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.config import DECISIONS
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.maintainer.decisions import decisions_router
from retrospeedlab.backend.maintainer.model import MaintainerRun
from retrospeedlab.backend.maintainer.ops import PURPOSE
from retrospeedlab.backend.maintainer.router import router as maintainer_router
from retrospeedlab.console import CONSOLE_URL
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS
from tests.backend.test_owner_decisions import OWNER, confirmed

scenarios("features/steward_contract.feature")

BACKEND = API_URL
KEY = "upload-key"
RUN_PREFIX = "contract-"


# the other backend tests count the runs and read the switch, so nothing of these scenarios stays behind
@pytest.fixture(autouse=True)
def nothing_left() -> Iterator[None]:
    yield
    with Session(engine) as session:
        session.execute(delete(AutonomySwitch))
        session.execute(delete(MaintainerRun).where(MaintainerRun.name.startswith(RUN_PREFIX)))
        session.commit()


# the routes repo-steward calls, without the backend's start-up, whose background loops need the real services
def steward_routes() -> FastAPI:
    routes = FastAPI()
    routes.include_router(maintainer_router)
    routes.include_router(autonomy_router)
    assert DECISIONS is not None
    routes.include_router(decisions_router(DECISIONS))
    return routes


@given("repo-steward's clients reach the backend", target_fixture="steward")
def steward(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    Base.metadata.create_all(engine)
    routes = steward_routes()
    monkeypatch.setattr(Backend, "client", lambda self: TestClient(routes, base_url=self.api, headers=self.headers))
    backend = TestClient(routes, base_url=BACKEND)
    # only repo-steward's own calls reach the test routes; every other httpx user keeps the real one
    monkeypatch.setattr(runs, "httpx", SimpleNamespace(put=backend.put, HTTPError=httpx.HTTPError))
    monkeypatch.setattr(plans, "httpx", SimpleNamespace(get=backend.get))
    owner = TestClient(routes, base_url=BACKEND, follow_redirects=False)
    return {"backend": Backend(BACKEND, KEY), "owner": owner}


@when(parsers.parse('the steward proposes "{step}" on {host}'))
def proposes(steward: dict[str, Any], step: str, host: str) -> None:
    proposal = Proposal(new_id(), "thread", host, tuple(step.split(" ")), "the journal fills the disk")
    steward["backend"].propose(proposal)
    steward["proposal"] = proposal


@when("the owner approves it on the decision page the console's Approve button opens")
def owner_approves(steward: dict[str, Any]) -> None:
    steward["component"] = proposal_button(steward["proposal"])
    steward["page"] = steward["owner"].get(decision_url(BACKEND, steward["component"]))
    confirmed(steward, steward["owner"], OWNER)


@then("the owner returns to the console with the decision the steward waits for")
def returns_to_console(steward: dict[str, Any]) -> None:
    assert steward["answer"].headers["location"] == f"{CONSOLE_URL}/?decided={steward['component']}"


@then("the steward gets a run approval for exactly that step")
def signed_step(steward: dict[str, Any]) -> None:
    proposal: Proposal = steward["proposal"]
    token = steward["backend"].approval(proposal.id)
    verified = verify_run(GATE_KEY, PURPOSE, proposal.host, proposal.words, token, int(time.time()), GATE_SECONDS)
    assert verified[0] == token.split(".")[1]


@when(
    parsers.parse("the steward records a run with {pull_requests:d} pull requests and {issues:d} resolved issue"),
    target_fixture="run",
)
def records(pull_requests: int, issues: int) -> str:
    name = f"{RUN_PREFIX}{new_id()}"
    runs.publish_run(BACKEND, KEY, name, pull_requests, issues)
    return name


@when("the owner pauses autonomy")
def pauses() -> None:
    with Session(engine) as session:
        session.merge(AutonomySwitch(id=SWITCH_ID, paused=True))
        session.commit()


@then("the backend keeps the run")
def counted(run: str) -> None:
    with Session(engine) as session:
        recorded = session.scalars(select(MaintainerRun).where(MaintainerRun.name == run)).one()
    assert (recorded.pull_requests, recorded.resolved_issues) == (2, 1)


@then("the steward's plans are held")
def held() -> None:
    assert held_back(f"{BACKEND}/autonomy/switch", KEY)
