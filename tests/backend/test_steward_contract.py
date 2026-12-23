import secrets
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ops_gate.approval import verify_table
from pytest_bdd import given, parsers, scenarios, then, when
from repo_steward import backend as steward_backend
from repo_steward import plans, runs
from repo_steward.backend import Backend
from repo_steward.plans import held_back
from repo_steward.state import new_id
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL
from retrospeedlab.backend.autonomy.router import router as autonomy_router
from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.maintainer.model import MaintainerRun, OpsApproval
from retrospeedlab.backend.maintainer.ops import PURPOSE, signed_table
from retrospeedlab.backend.maintainer.router import router as maintainer_router
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS
from tests.backend.test_ops_tables import TABLE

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
    return routes


@given("repo-steward's clients reach the backend", target_fixture="steward")
def steward(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    Base.metadata.create_all(engine)
    routes = steward_routes()

    def client(base_url: str, headers: dict[str, str], timeout: float) -> TestClient:
        return TestClient(routes, base_url=base_url, headers=headers)

    monkeypatch.setattr(steward_backend, "httpx", SimpleNamespace(Client=client))
    backend = TestClient(routes, base_url=BACKEND)
    # only repo-steward's own calls reach the test routes; every other httpx user keeps the real one
    monkeypatch.setattr(runs, "httpx", SimpleNamespace(put=backend.put, HTTPError=httpx.HTTPError))
    monkeypatch.setattr(plans, "httpx", SimpleNamespace(get=backend.get))
    monkeypatch.setattr(ops, "merged_table", lambda commit: (commit, TABLE))
    # the gates already run main's table, so the steward's merge widens nothing and is signed on its own
    with Session(engine) as session:
        session.execute(delete(OpsApproval))
        signed_table(session, secrets.token_hex(20), int(time.time()), by_owner=True)
        session.commit()
    return {"backend": Backend(BACKEND, KEY), "gates": backend}


@when("the steward asks the backend to sign main's ops table after a merge")
def asks_to_sign(steward: dict[str, Any]) -> None:
    steward["commit"] = secrets.token_hex(20)
    steward["backend"].sign_table(steward["commit"])


@then("mado and kura each get that table signed for their gate")
def signed_for_gates(steward: dict[str, Any]) -> None:
    for host in ("mado", "kura"):
        found = steward["gates"].get(f"/maintainer/ops-approvals/{host}").json()
        [approval] = [kept for kept in found if kept["commit"] == steward["commit"]]
        assert verify_table(GATE_KEY, PURPOSE, host, approval, int(time.time()), GATE_SECONDS) == TABLE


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
