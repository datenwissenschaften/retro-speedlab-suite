import re

from ..lab_runs.model import LabRun
from ..live.speedrun import Speedrun
from ..narration.facts import clock

PERCENT = 100
OUTCOME_WORDS = {"deployed": "shipped code", "notes": "added notes", "rejected": "was rejected"}
WORD_BREAK = re.compile(r"(?<=[a-z])(?=[A-Z0-9])")


def words(state: str) -> str:
    return WORD_BREAK.sub(" ", state)


def how_line(title: str, site: str) -> str:
    return (
        f"An AI speedruns {title}, an 8-bit game designed by an AI: search workers try millions of inputs from save "
        "states, and every run is proven frame-exact from power-on. Three RetroSpeedLab24 games are searched at once "
        "and take turns on stream. "
        f"{site}/how-it-works"
    )


def stats_line(run: Speedrun, site: str) -> str:
    names = {level.name for level in run.levels}
    cleared = sum(split.level in names for split in run.splits)
    if run.won:
        status = f"beaten from power-on in {clock(run.seconds)}"
    elif run.stuck is not None:
        status = f"stuck in {words(run.stuck.state)} after {run.stuck.searches} tries"
    else:
        status = f"searching {words(run.searching)}"
    return (
        f"{cleared} of {len(run.levels)} levels cleared · proven run {clock(run.seconds)} · {status} · {site}/progress"
    )


def lab_line(runs: list[LabRun], headline: str | None, site: str) -> str:
    if not runs:
        return f"No lab run on this game yet. {site}/progress"
    shipped = round(PERCENT * sum(run.outcome == "deployed" for run in runs) / len(runs))
    last = runs[0]
    summary = headline if headline is not None else f"it {OUTCOME_WORDS[last.outcome]}"
    return (
        f"{len(runs)} lab runs so far, {shipped}% shipped code. Last run: {summary} "
        f"({round(last.minutes)} min, {last.subagents} subagent tasks). {site}/progress"
    )
