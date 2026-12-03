from dataclasses import dataclass
from datetime import datetime

from retrospeedlab.docs_site.cells import Cell, Table, Tile, bar, number, pill, text
from retrospeedlab.docs_site.labels import (
    MINUTES_PER_HOUR,
    NOT_YET,
    age_label,
    count_label,
    dollars,
    game_title,
    rounded,
    share_label,
    tenths,
)
from retrospeedlab.docs_site.payloads import LabRunSummary, LabTraceRun

SHIPPED = "deployed"


@dataclass(slots=True, frozen=True)
class LabStats:
    runs: int
    shipped_share: float
    turns: int
    minutes_per_run: float
    cost_per_run: float
    cost_per_shipped: float | None
    tool_errors_per_run: float


def lab_stats(runs: list[LabRunSummary]) -> LabStats:
    shipped = sum(run.outcome == SHIPPED for run in runs)
    cost = sum(run.cost_usd for run in runs)
    return LabStats(
        runs=len(runs),
        shipped_share=shipped / len(runs),
        turns=sum(run.turns for run in runs),
        minutes_per_run=sum(run.minutes for run in runs) / len(runs),
        cost_per_run=cost / len(runs),
        cost_per_shipped=cost / shipped if shipped else None,
        tool_errors_per_run=sum(run.tool_errors for run in runs) / len(runs),
    )


def lab_tile(runs: list[LabRunSummary]) -> Tile:
    if not runs:
        return Tile("Lab runs", "0", "the first is on its way")
    return Tile("Lab runs", count_label(len(runs)), f"{share_label(lab_stats(runs).shipped_share)} shipped code")


def agent_numbers_table(runs: list[LabRunSummary]) -> Table:
    columns = [text("Measure"), number("Value")]
    empty = "No lab run has finished yet."
    if not runs:
        return Table(columns, [], empty, None, None)
    stats = lab_stats(runs)
    shipped = NOT_YET if stats.cost_per_shipped is None else dollars(stats.cost_per_shipped)
    rows: list[list[Cell]] = [
        ["Minutes per lab run", tenths(stats.minutes_per_run)],
        ["Model turns", count_label(stats.turns)],
        ["Failed tool calls per run", tenths(stats.tool_errors_per_run)],
        ["Cost per lab run", dollars(stats.cost_per_run)],
        ["Cost per shipped change", shipped],
    ]
    takeaway = (
        f"{share_label(stats.shipped_share)} of {count_label(stats.runs)} lab runs shipped code,"
        f" at {dollars(stats.cost_per_run)} a run."
    )
    return Table(columns, rows, empty, takeaway, "Costs are at API prices.")


def lab_traces_table(runs: list[LabTraceRun], titles: dict[str, str], now: datetime) -> Table:
    highest = max((run.cost_usd for run in runs), default=0)
    cost = sum(run.cost_usd for run in runs)
    hours = sum(run.minutes for run in runs) / MINUTES_PER_HOUR
    rows: list[list[Cell]] = [
        [
            age_label(run.started_at, now),
            game_title(titles, run.game),
            pill(run.outcome),
            count_label(run.rounds),
            count_label(rounded(run.minutes)),
            bar(dollars(run.cost_usd), run.cost_usd, highest),
            count_label(run.input_tokens),
            count_label(run.output_tokens),
            count_label(run.tool_calls),
        ]
        for run in sorted(runs, key=lambda run: run.started_at, reverse=True)
    ]
    return Table(
        [
            text("Started"),
            text("Game"),
            text("Outcome"),
            number("Rounds"),
            number("Minutes"),
            number("Cost"),
            number("Input tokens"),
            number("Output tokens"),
            number("Tool calls"),
        ],
        rows,
        "No lab run has been traced yet.",
        f"The last {len(runs)} traced runs cost {dollars(cost)} over {tenths(hours)} hours of agent work."
        if runs
        else None,
        None,
    )
