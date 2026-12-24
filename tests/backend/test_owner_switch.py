import asyncio
import shutil
from pathlib import Path
from typing import Any

import pyarrow as pa
import pytest
from deltalake import write_deltalake
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.commands import NOT_OWNER, switched
from retrospeedlab.backend.autonomy.switch import PAUSED, paused
from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.engagement.shipped import ExperimentWinner, ship_winners
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import ENGAGEMENT_EXPERIMENTS

scenarios("features/owner_switch.feature")

OWNER = "1001"
STRANGER = "4242"


@pytest.fixture
def world() -> dict[str, Any]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    with Session(engine) as session:
        session.execute(delete(ExperimentWinner))
        session.commit()
    return {"told": []}


@when(parsers.parse("the owner uses /{action}"))
def owner_uses(world: dict[str, Any], action: str) -> None:
    world["answer"] = switched(OWNER, OWNER, action)


@when(parsers.parse("someone else uses /{action}"))
def stranger_uses(world: dict[str, Any], action: str) -> None:
    world["answer"] = switched(OWNER, STRANGER, action)


@then("autonomous publishing is paused")
def is_paused() -> None:
    with Session(engine) as session:
        assert paused(session)


@then("autonomous publishing runs")
def runs() -> None:
    with Session(engine) as session:
        assert not paused(session)


@then("the owner is told that nothing goes out until /resume")
def told_paused(world: dict[str, Any]) -> None:
    assert world["answer"] == PAUSED and "/resume" in PAUSED


@then("they are told that only the owner may")
def told_not_owner(world: dict[str, Any]) -> None:
    assert world["answer"] == NOT_OWNER


@given(parsers.parse("the lake names {winner} the winner of {experiment}"))
def lake_winner(world: dict[str, Any], winner: str, experiment: str) -> None:
    rows = [{"experiment": experiment, "metric": "click_rate", "primary": True, "winner": winner}]
    write_deltalake(ENGAGEMENT_EXPERIMENTS.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()


@when("the backend ships the winners twice")
def ships_twice(world: dict[str, Any]) -> None:
    async def tell(text: str) -> None:
        world["told"].append(text)

    asyncio.run(ship_winners(tell))
    asyncio.run(ship_winners(tell))


@then("the owner's channel hears once, in plain words, that the main button now says 'Beat me'")
def heard_once(world: dict[str, Any]) -> None:
    assert world["told"] == ["🧪 The main button now says 'Beat me': more people clicked it."]


@then("nobody is mentioned")
def nobody_mentioned(world: dict[str, Any]) -> None:
    assert all("<@" not in text for text in world["told"])
