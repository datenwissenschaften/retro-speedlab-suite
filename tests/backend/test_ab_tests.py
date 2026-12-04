import shutil
from pathlib import Path
from typing import Any

import pyarrow as pa
import pytest
from deltalake import write_deltalake
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.engagement.shipped import ExperimentWinner
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import ENGAGEMENT_EXPERIMENTS
from retrospeedlab.backend.main import app
from retrospeedlab.experiments import EXPERIMENTS

scenarios("features/ab_tests.feature")

KEY = "console-key"
CALLERS = {
    "the owner's console": {"Authorization": f"Bearer {KEY}"},
    "someone with another key": {"Authorization": "Bearer guess"},
    "someone without a key": {},
}
PERCENT = 100
CI_HALF_WIDTH = 0.014


@pytest.fixture
def world() -> dict[str, Any]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    with Session(engine) as session:
        session.execute(delete(ExperimentWinner))
        session.commit()
    return {"client": TestClient(app), "rows": []}


def judged(world: dict[str, Any]) -> None:
    table = pa.Table.from_pylist(world["rows"])
    write_deltalake(ENGAGEMENT_EXPERIMENTS.uri, table, mode="overwrite", schema_mode="overwrite")
    lake.served_rows.clear()


@given(
    parsers.re(
        r"the lake judged (?P<experiment>\w+) on (?P<metric>\w+): (?P<control>\w+) (?P<control_n>\d+) visits at "
        r"(?P<control_rate>[\d.]+)%, (?P<treatment>\w+) (?P<treatment_n>\d+) at (?P<treatment_rate>[\d.]+)%, "
        r"lift (?P<effect>[+-][\d.]+) pp"
    ),
    converters={"control_n": int, "treatment_n": int, "control_rate": float, "treatment_rate": float, "effect": float},
)
def lake_judged(
    world: dict[str, Any],
    experiment: str,
    metric: str,
    control: str,
    control_n: int,
    control_rate: float,
    treatment: str,
    treatment_n: int,
    treatment_rate: float,
    effect: float,
) -> None:
    lift = effect / PERCENT
    world["rows"] = [
        {
            "experiment": experiment,
            "kind": "ab",
            "metric": metric,
            "primary": True,
            "control": control,
            "treatment": treatment,
            "control_n": control_n,
            "treatment_n": treatment_n,
            "enough": True,
            "control_estimate": control_rate / PERCENT,
            "treatment_estimate": treatment_rate / PERCENT,
            "effect": lift,
            "ci_lower": lift - CI_HALF_WIDTH,
            "ci_upper": lift + CI_HALF_WIDTH,
            "confidence": 0.95,
            "verdict": "inconclusive",
            "winner": None,
        }
    ]
    judged(world)


@given(parsers.parse("the lake names {winner} the winner of {experiment}"))
def lake_winner(world: dict[str, Any], winner: str, experiment: str) -> None:
    world["rows"] = [{**row, "winner": winner, "verdict": "better"} for row in world["rows"]]
    judged(world)


@when(parsers.parse("the backend ships {winner} for {experiment}"))
def ships(winner: str, experiment: str) -> None:
    with Session(engine) as session:
        session.merge(ExperimentWinner(experiment=experiment, winner=winner))
        session.commit()


@when(parsers.parse("{caller} asks for the A/B tests"))
def asks(world: dict[str, Any], caller: str) -> None:
    world["response"] = world["client"].get("/lakehouse/ab-tests", headers=CALLERS[caller])


def group(world: dict[str, Any], experiment: str) -> dict[str, Any]:
    response = world["response"]
    assert response.status_code == 200
    [found] = [group for group in response.json()["groups"] if group["name"].startswith(f"{experiment} · ")]
    return found


def row_of(world: dict[str, Any], experiment: str, variant: str) -> list[Any]:
    [found] = [row for row in group(world, experiment)["rows"] if row[0] == variant]
    return found


@then(parsers.parse("{experiment} is a visit test that is still running"))
def running(world: dict[str, Any], experiment: str) -> None:
    found = group(world, experiment)
    assert found["name"] == f"{experiment} · visit · click · running"
    assert found["columns"] == ["Variant", "Visitors", "Goal rate", "Lift vs control"]
    assert world["response"].json()["day"] is None


@then(parsers.parse("its {variant} row reads {visitors:d} visitors, {rate} and {lift}"))
def variant_row(world: dict[str, Any], variant: str, visitors: int, rate: str, lift: str) -> None:
    assert row_of(world, "cta_copy", variant) == [variant, visitors, rate, lift]


@then(parsers.parse("{experiment} is decided for {winner}"))
def decided(world: dict[str, Any], experiment: str, winner: str) -> None:
    assert group(world, experiment)["name"].endswith(f" · decided: {winner}")


@then(parsers.parse("{experiment} has shipped {winner}"))
def has_shipped(world: dict[str, Any], experiment: str, winner: str) -> None:
    assert group(world, experiment)["name"].endswith(f" · shipped: {winner}")


@then("every experiment of the suite is listed")
def every_experiment(world: dict[str, Any]) -> None:
    names = [found["name"].split(" · ")[0] for found in world["response"].json()["groups"]]
    assert names == list(EXPERIMENTS)


@then(parsers.parse("{experiment} is waiting for data with {control} and {treatment}"))
def waiting(world: dict[str, Any], experiment: str, control: str, treatment: str) -> None:
    found = group(world, experiment)
    assert found["name"].endswith(" · no data yet")
    assert found["rows"] == [[control, None, None, "control"], [treatment, None, None, None]]


@then(parsers.parse("the answer is {status:d}"))
def answer(world: dict[str, Any], status: int) -> None:
    assert world["response"].status_code == status
