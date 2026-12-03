import shlex
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import msgspec
from loguru import logger

from retrospeedlab.engine.atomic import READABLE, atomic_write
from retrospeedlab.engine.collection import listed, load_collection
from retrospeedlab.runner.allocation import static_workers
from retrospeedlab.runner.game_config import GAME_CONFIG, LAB_CONFIG, Slot, write_game_config
from retrospeedlab.runner.lab.choice import LAST_LAB_RUN
from retrospeedlab.runner.lab.facts import lab_facts
from retrospeedlab.runner.lab.kept import kept_files, restore_broken
from retrospeedlab.runner.lab.limits import PAUSE_FILE, UsageLimit, usage_limit
from retrospeedlab.runner.lab.session import PROMPT, Session, work
from retrospeedlab.runner.lab.ship import ship
from retrospeedlab.runner.lab.workspace import (
    AGENT_WRITABLE,
    COLLECTION_IN_CLONE,
    checkout,
    git,
    tools_environment,
    workspace,
)
from retrospeedlab.runner.rotation import best_runs_until_next_turn
from retrospeedlab.runner.settings import RunnerSettings
from retrospeedlab.search.events import LAB_EVENTS, Events, load_events, now
from retrospeedlab.search.lab.marker import AgentBranch, LabMarker
from retrospeedlab.search.lab.record import record_lab_run
from retrospeedlab.search.lab.reports import REPORT_SUFFIX, REPORTS_DIR, publish_reports
from retrospeedlab.search.lab.tracing import DEPLOYED
from retrospeedlab.search.lab.transcript import read_transcript
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.speedrun.routes import ROUTES_FILE
from retrospeedlab.search.speedrun.stuck import BARRED_FILE
from retrospeedlab.search.ui.relay import API_URL

STAMP = "%Y-%m-%dT%H%M"
LOGS_DIR = "lab"
AGENT = "claude"
WORKING = "working"
JUDGING = "judging"
STARTED = "started"
FINISHED = "finished"
SECONDS_PER_MINUTE = 60
OFF_STREAM = Slot(featured=False, policy=False)
LAB_BRANCH_PREFIX = "lab/"


@dataclass(slots=True, frozen=True)
class LabRequest:
    slug: str
    reason: str


@dataclass(slots=True, frozen=True)
class LabJob:
    slug: str
    stamp: str
    config: Path
    marker: Path
    session: Session
    base: str
    verify: list[str]
    until: float
    work_until: float
    events: Events

    def publish(self, kind: str, fields: dict[str, str | int]) -> None:
        payload = {"game": self.slug, "stamp": self.stamp, "kind": kind, **fields, "at": now()}
        self.events.publish(LAB_EVENTS, f"{self.slug}/{self.stamp}", payload)


def verify_command(slug: str, lab_config: Path, routes: Path) -> list[str]:
    module = "retrospeedlab.search.speedrun.run"
    return ["uv", "run", "python", "-m", module, "verify", slug, str(lab_config), str(routes)]


def prepare(settings: RunnerSettings, slug: str) -> LabJob:
    stamp = datetime.now(UTC).strftime(STAMP)
    game_dir = settings.working / slug
    config = game_dir / GAME_CONFIG
    core = load_config(config)
    log = game_dir / LOGS_DIR / f"{stamp}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    (game_dir / REPORTS_DIR).mkdir(parents=True, exist_ok=True)
    for folder in (game_dir, game_dir / REPORTS_DIR):
        folder.chmod(AGENT_WRITABLE)
    clone = checkout(settings.lab, settings.working)
    environment = tools_environment(settings.working)
    on_clone = settings.model_copy(update={"collection": clone / COLLECTION_IN_CLONE})
    lab_config = write_game_config(
        on_clone, slug, OFF_STREAM, static_workers(on_clone.search.speedrun), None, LAB_CONFIG
    )
    lab_config.chmod(READABLE)
    verify = verify_command(slug, lab_config, tas_dir(core) / ROUTES_FILE)
    work_until = time.time() + settings.lab.minutes * SECONDS_PER_MINUTE
    until = work_until + settings.lab.check_minutes * (len(settings.lab.checks) + 1) * SECONDS_PER_MINUTE
    base = git(clone, environment, "rev-parse", "HEAD")
    session = Session(clone, game_dir, log, environment)
    events = load_events(core.events)
    return LabJob(slug, stamp, config, core.paths.lab_run, session, base, verify, until, work_until, events)


def report_path(game_dir: Path, stamp: str) -> Path:
    return game_dir / REPORTS_DIR / f"{stamp}{REPORT_SUFFIX}"


def show(job: LabJob, phase: str) -> None:
    branch = AgentBranch(str(job.session.log), str(job.session.clone))
    marker = LabMarker(job.until, job.work_until, phase, job.base, {AGENT: branch}, None)
    atomic_write(job.marker, msgspec.json.encode(marker), READABLE)


def prompt(settings: RunnerSettings, job: LabJob, request: LabRequest) -> str:
    game = listed(load_collection(job.session.clone / COLLECTION_IN_CLONE), request.slug)
    return PROMPT.read_text(encoding="utf-8").format(
        title=game.title,
        slug=game.slug,
        number=game.number,
        reason=request.reason,
        minutes=settings.lab.minutes,
        game_dir=job.session.game_dir,
        report=report_path(job.session.game_dir, job.stamp),
        checks="; ".join(f"`{check}`" for check in settings.lab.checks),
        verify=f"`{shlex.join(job.verify)}`",
        facts=lab_facts(API_URL, request.slug),
    )


def attempt(settings: RunnerSettings, job: LabJob, request: LabRequest) -> tuple[str, int]:
    show(job, WORKING)
    job.publish(STARTED, {})
    try:
        kept = kept_files(job.session.game_dir)
        work(settings.lab, job.session, prompt(settings, job, request))
        if (until := usage_limit(job.session.log, datetime.now(UTC))) is not None:
            raise UsageLimit(until)
        restore_broken(job.session.game_dir, kept)
        show(job, JUDGING)
        job.publish(JUDGING, {})
        branch = f"{LAB_BRANCH_PREFIX}{job.slug}-{job.stamp}"
        report = report_path(job.session.game_dir, job.stamp)
        return ship(settings.lab, job.session.clone, job.base, job.session.environment, job.verify, branch, report)
    finally:
        job.marker.unlink(missing_ok=True)
        count_lab_run(job.marker.with_name(LAST_LAB_RUN), job.session.log)


def reached_model(log: Path) -> bool:
    return log.is_file() and sum(lab_round.cost for lab_round in read_transcript(log)) > 0


def count_lab_run(last_lab_run: Path, log: Path) -> None:
    if not reached_model(log):
        logger.info("The lab session got no paid answer from the model, so the game stays due for a lab run")
        return
    last_lab_run.touch()


def lift_bars(outcome: str, output: Path) -> None:
    barred = output / BARRED_FILE
    if outcome != DEPLOYED or not barred.is_file():
        return
    logger.info(f"The shipped lab change searches its barred states again: {barred.read_text(encoding='utf-8')}")
    barred.unlink()


def publish_every_report(working: Path, slugs: list[str]) -> None:
    for slug in slugs:
        config = working / slug / GAME_CONFIG
        if config.exists():
            publish_reports(load_config(config), config.parent)


def skip_window(settings: RunnerSettings, limit: UsageLimit) -> None:
    logger.warning(str(limit))
    best_runs_until_next_turn(settings)


def run_lab(settings: RunnerSettings, request: LabRequest) -> None:
    logger.info(f"Lab run on {request.slug}: {request.reason}")
    job = prepare(settings, request.slug)
    try:
        outcome, commits = attempt(settings, job, request)
    except UsageLimit as limit:
        (workspace(settings.working) / PAUSE_FILE).write_text(limit.until.isoformat(), encoding="utf-8")
        skip_window(settings, limit)
        return
    logger.info(f"Lab run {job.stamp} on {request.slug}: {outcome} with {commits} commits")
    job.publish(FINISHED, {"outcome": outcome, "commits": commits})
    lift_bars(outcome, tas_dir(load_config(job.config)))
    publish_every_report(settings.working, [game.slug for game in load_collection(settings.collection).games])
    record_lab_run(job.config, job.session.log, job.stamp, job.base, outcome, commits)
