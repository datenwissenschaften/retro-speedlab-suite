from pathlib import Path

import httpx
import typer
from loguru import logger

from retrospeedlab.search.lab.progress import score_previous_run
from retrospeedlab.search.lab.timeline import timeline
from retrospeedlab.search.lab.tracing import LabRun, run_scores, send_trace
from retrospeedlab.search.lab.transcript import Round, read_transcript
from retrospeedlab.search.logger import LOG_LEVEL, setup_logging
from retrospeedlab.search.settings import SearchConfig, load_config
from retrospeedlab.search.ui.relay import API_URL, upload_key

TIMEOUT_SECONDS = 60.0
COUNTED = ("turns", "subagents", "commits", "tool_errors")


def summary(run: LabRun, rounds: list[Round]) -> dict[str, object]:
    scores = run_scores(run, rounds)
    counted = {name: int(scores[name]) for name in COUNTED}
    measured = {"cost_usd": round(scores["cost_usd"], 4), "minutes": round(scores["minutes"], 2)}
    return {"outcome": run.outcome, **measured, **counted, "timeline": timeline(rounds)}


def publish_lab_run(settings: SearchConfig, run: LabRun, rounds: list[Round]) -> None:
    if not settings.ui.enable:
        return
    headers = {"X-API-Key": upload_key()}
    with httpx.Client(base_url=API_URL, headers=headers, timeout=TIMEOUT_SECONDS) as client:
        try:
            client.put(f"/lab-runs/{run.game}/{run.stamp}", json=summary(run, rounds)).raise_for_status()
        except httpx.HTTPError as error:
            logger.warning(f"The lab run {run.stamp} was not published: {error}")
            return
    logger.info(f"The lab run {run.stamp} is published")


app = typer.Typer()


@app.command()
def record_lab_run(config: Path, log: Path, stamp: str, base: str, outcome: str, commits: int) -> None:
    settings = load_config(config)
    setup_logging(LOG_LEVEL)
    run = LabRun(settings.game.id, stamp, base, outcome, commits)
    rounds = read_transcript(log)
    if not rounds:
        raise ValueError(f"the lab log {log} has no finished round")
    publish_lab_run(settings, run, rounds)
    send_trace(settings.agent.traces, run, rounds)
    score_previous_run(settings, stamp)


if __name__ == "__main__":
    app()
