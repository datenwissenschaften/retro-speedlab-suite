from datetime import UTC, datetime

import msgspec

from retrospeedlab.docs_site.agents import agent_numbers_table, lab_tile, lab_traces_table
from retrospeedlab.docs_site.cells import Bar, Tile, pill
from retrospeedlab.docs_site.payloads import LabRunSummary, LabTraceRun

NOW = datetime(2026, 11, 22, 10, 35, tzinfo=UTC)


def summary(outcome: str, cost: float) -> LabRunSummary:
    return LabRunSummary(outcome=outcome, cost_usd=cost, minutes=30, turns=600, tool_errors=1)


def trace(started_at: str, cost: float) -> LabTraceRun:
    run = {
        "game": "comet_courier",
        "outcome": "deployed",
        "started_at": started_at,
        "rounds": 2,
        "minutes": 45,
        "cost_usd": cost,
        "tool_calls": 140,
        "input_tokens": 2_000,
        "output_tokens": 40_000,
    }
    return msgspec.convert(run, type=LabTraceRun, strict=False)


def test_all_lab_runs_are_summed_the_shipped_ones_priced_and_the_shipped_share_said_in_one_sentence() -> None:
    table = agent_numbers_table([summary("deployed", 3), summary("notes", 1)])
    assert table.rows == [
        ["Minutes per lab run", "30.0"],
        ["Model turns", "1,200"],
        ["Failed tool calls per run", "1.0"],
        ["Cost per lab run", "$2.00"],
        ["Cost per shipped change", "$4.00"],
    ]
    assert table.takeaway == "50.0% of 2 lab runs shipped code, at $2.00 a run."
    assert agent_numbers_table([summary("notes", 1)]).rows[4] == ["Cost per shipped change", "—"]
    empty = agent_numbers_table([])
    assert (empty.rows, empty.takeaway, empty.note) == ([], None, None)


def test_the_lab_runs_and_their_shipped_share_make_a_tile() -> None:
    runs = [summary("deployed", 3), summary("notes", 1), summary("deployed", 1)]
    assert lab_tile(runs) == Tile("Lab runs", "3", "66.7% shipped code")
    assert lab_tile([]).value == "0"


def test_the_traced_lab_runs_list_newest_first_by_game_title_with_a_cost_bar_and_the_total() -> None:
    table = lab_traces_table(
        [trace("2026-11-21T10:35:00Z", 1.5), trace("2026-11-22T07:35:00Z", 3)], {"comet_courier": "Pip Express"}, NOW
    )
    assert [row[0] for row in table.rows] == ["3 h ago", "1 d ago"]
    assert table.rows[0][1:] == ["Pip Express", pill("deployed"), "2", "45", Bar("$3.00", 1), "2,000", "40,000", "140"]
    assert table.takeaway == "The last 2 traced runs cost $4.50 over 1.5 hours of agent work."
