from pydantic import BaseModel

from retrospeedlab.experiments import EXPERIMENTS, Experiment, Scope

from .lake import Row

PERCENT = 100
CONTROL = "control"
UNITS = {Scope.VISIT: "Visitors", Scope.TIME: "Blocks"}
COLUMNS = ("Variant", "{units}", "Goal rate", "Lift vs control")

Cell = str | int | None


# the table shape of the owner's console: one group per test, a row per variant
class AbTest(BaseModel):
    name: str
    columns: list[str]
    rows: list[list[Cell]]


class AbTests(BaseModel):
    day: None
    groups: list[AbTest]


def shown(value: float, scope: Scope) -> str:
    return f"{value * PERCENT:.2f}%" if scope is Scope.VISIT else f"{value:.2f}"


def signed(value: float, scope: Scope) -> str:
    return f"{value * PERCENT:+.2f}" if scope is Scope.VISIT else f"{value:+.2f}"


def lift(row: Row, scope: Scope) -> str | None:
    if row["effect"] is None:
        return None
    unit = " pp" if scope is Scope.VISIT else ""
    interval = (
        f"{row['confidence'] * PERCENT:.0f}% CI {signed(row['ci_lower'], scope)} to {signed(row['ci_upper'], scope)}"
    )
    return f"{signed(row['effect'], scope)}{unit} ({interval})"


def rate(value: float | None, scope: Scope) -> str | None:
    return None if value is None else shown(value, scope)


def status(row: Row | None, shipped: str | None) -> str:
    if shipped is not None:
        return f"shipped: {shipped}"
    if row is None:
        return "no data yet"
    if row["winner"] is not None:
        return f"decided: {row['winner']}"
    return "running" if row["enough"] else "gathering data"


def variant_rows(experiment: Experiment, row: Row | None) -> list[list[Cell]]:
    control, treatment = experiment.variants
    if row is None:
        return [[control, None, None, CONTROL], [treatment, None, None, None]]
    scope = experiment.scope
    return [
        [control, row["control_n"], rate(row["control_estimate"], scope), CONTROL],
        [treatment, row["treatment_n"], rate(row["treatment_estimate"], scope), lift(row, scope)],
    ]


def ab_test(name: str, row: Row | None, shipped: str | None) -> AbTest:
    experiment = EXPERIMENTS[name]
    goal = "/".join(experiment.goals) if row is None else row["metric"]
    columns = [column.format(units=UNITS[experiment.scope]) for column in COLUMNS]
    title = f"{name} · {experiment.scope} · {goal} · {status(row, shipped)}"
    return AbTest(name=title, columns=columns, rows=variant_rows(experiment, row))


# each test's primary goal, as the lake judged it; the numbers are the lake's own
def ab_tests(found: list[Row], shipped: dict[str, str]) -> AbTests:
    primary: dict[str, Row] = {row["experiment"]: row for row in found if row["kind"] == "ab" and row["primary"]}
    groups = [
        ab_test(name, primary[name] if name in primary else None, shipped[name] if name in shipped else None)
        for name in EXPERIMENTS
    ]
    return AbTests(day=None, groups=groups)
