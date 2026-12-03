import time
from collections.abc import Iterator
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ops_gate.approval import verify_run
from pytest_bdd import given, parsers, scenarios, then, when
from repo_steward import plans, runs
from repo_steward.interface.buttons import WAIT_SECONDS
from repo_steward.interface.cards import proposal_button
from repo_steward.interface.clicks import DiscordClicks
from repo_steward.interface.components import PRIMARY, button
from repo_steward.plans import held_back
from repo_steward.proposals import Proposal, new_id
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.router import router as autonomy_router
from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.maintainer.model import MaintainerRun
from retrospeedlab.backend.maintainer.ops import PURPOSE
from retrospeedlab.backend.maintainer.router import router as maintainer_router
from retrospeedlab.backend.promotion.router import interactions_router
from tests.backend.test_maintainer import GATE_KEY, GATE_SECONDS
from tests.backend.test_maintainer import button as interaction
from tests.backend.test_promotion import APPROVER, SETTINGS, clicked

scenarios("features/steward_contract.feature")

BACKEND = "http://testserver"
KEY = "upload-key"
SURFACE = "item_9"
NO_WAIT = 0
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


@given("repo-steward's clients reach the backend", target_fixture="clicks")
def steward(monkeypatch: pytest.MonkeyPatch) -> DiscordClicks:
    Base.metadata.create_all(engine)
    routes = steward_routes()
    monkeypatch.setattr(
        DiscordClicks, "client", lambda self: TestClient(routes, base_url=self.api, headers=self.headers)
    )
    backend = TestClient(routes, base_url=BACKEND)
    # only repo-steward's own calls reach the test routes; every other httpx user keeps the real one
    monkeypatch.setattr(runs, "httpx", SimpleNamespace(put=backend.put, HTTPError=httpx.HTTPError))
    monkeypatch.setattr(plans, "httpx", SimpleNamespace(get=backend.get))
    return DiscordClicks(BACKEND, KEY)


@when(parsers.parse('the steward proposes "{step}" on {host}'), target_fixture="proposal")
def proposes(clicks: DiscordClicks, step: str, host: str) -> Proposal:
    proposal = Proposal(new_id(), "thread", host, tuple(step.split(" ")), "the journal fills the disk")
    clicks.propose(proposal)
    return proposal


@when("the owner clicks the steward's Approve button")
def owner_approves(proposal: Proposal) -> None:
    discord = FastAPI()
    discord.include_router(interactions_router(SETTINGS, None))
    custom_id = button(SURFACE, proposal_button(proposal), "Approve", PRIMARY)["custom_id"]
    clicked(TestClient(discord), interaction(APPROVER, str(custom_id)), "30")


@then("the steward reads the click and takes it")
def takes_the_click(clicks: DiscordClicks, proposal: Proposal) -> None:
    [click] = [click for click in clicks.waiting(WAIT_SECONDS) if click.component == proposal_button(proposal)]
    clicks.taken(click.id)
    assert click.surface == SURFACE
    assert click.id not in [taken.id for taken in clicks.waiting(NO_WAIT)]


@then("the steward gets a run approval for exactly that step")
def signed_step(clicks: DiscordClicks, proposal: Proposal) -> None:
    token = clicks.approval(proposal.id)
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
        session.merge(AutonomySwitch(id=SWITCH_ID, paused=True, message=None))
        session.commit()


@then("the backend keeps the run")
def counted(run: str) -> None:
    with Session(engine) as session:
        recorded = session.scalars(select(MaintainerRun).where(MaintainerRun.name == run)).one()
    assert (recorded.pull_requests, recorded.resolved_issues) == (2, 1)


@then("the steward's plans are held")
def held() -> None:
    assert held_back(f"{BACKEND}/autonomy/switch", KEY)
