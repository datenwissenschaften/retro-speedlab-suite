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

from retrospeedlab.backend.autonomy.desk import follow, show_switch
from retrospeedlab.backend.autonomy.switch import SWITCH_CARD, paused
from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.engagement.shipped import ExperimentWinner, card_of, ship_winners
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import ENGAGEMENT_EXPERIMENTS
from tests.console_server import ConsoleServer

scenarios("features/owner_console.feature")

NO_WAIT = 0


@pytest.fixture
def world() -> dict[str, Any]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    with Session(engine) as session:
        session.execute(delete(ExperimentWinner))
        session.commit()
    server = ConsoleServer()
    return {"server": server, "console": server.console()}


@given("the backend's cards in the owner's console")
def cards(world: dict[str, Any]) -> None:
    assert world["server"].cards == {}


@given(parsers.parse("the lake names {winner} the winner of {experiment}"))
def lake_winner(world: dict[str, Any], winner: str, experiment: str) -> None:
    rows = [{"experiment": experiment, "metric": "click_rate", "primary": True, "winner": winner}]
    write_deltalake(ENGAGEMENT_EXPERIMENTS.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()
    world["experiment"] = experiment


@when("the backend shows its switch")
def shows_switch(world: dict[str, Any]) -> None:
    with Session(engine) as session:
        show_switch(world["console"], paused(session))


@when(parsers.parse("the owner presses {label} on the switch"))
def presses_switch(world: dict[str, Any], label: str) -> None:
    world["server"].press(SWITCH_CARD, label.lower())


@when("the backend follows the console")
def follows(world: dict[str, Any]) -> None:
    follow(world["console"], NO_WAIT)


@when("the backend ships the winners twice")
def ships_twice(world: dict[str, Any]) -> None:
    asyncio.run(ship_winners(world["console"]))
    asyncio.run(ship_winners(world["console"]))


@when("the owner presses Seen on that card")
def presses_seen(world: dict[str, Any]) -> None:
    world["server"].press(card_of(world["experiment"]), "seen")


@then(parsers.parse("the console shows the switch with {label}"))
def switch_shows(world: dict[str, Any], label: str) -> None:
    shown = world["server"].shown(SWITCH_CARD)
    assert f'"text": "{label}"' in shown and '"event"' in shown


@then("autonomous publishing is paused")
def is_paused() -> None:
    with Session(engine) as session:
        assert paused(session)


@then("autonomous publishing runs")
def runs() -> None:
    with Session(engine) as session:
        assert not paused(session)


@then("every action of the owner is taken")
def all_taken(world: dict[str, Any]) -> None:
    assert world["server"].actions == []


@then("the console shows one card that says beat_the_ai wins cta_copy for everyone")
def winner_card(world: dict[str, Any]) -> None:
    server, card = world["server"], card_of(world["experiment"])
    assert server.puts(card) == 1
    assert "A/B test cta_copy: beat_the_ai wins and is now what everyone gets." in server.shown(card)


@then("that card is gone")
def card_gone(world: dict[str, Any]) -> None:
    assert card_of(world["experiment"]) not in world["server"].cards
